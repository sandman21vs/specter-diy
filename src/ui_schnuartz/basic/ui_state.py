"""Runtime-friendly UI state helper for the MockUI.

Keeps track of the UI-specific state in a small, mutable object so the
navigation controller and menus can be kept stateless and simple.
"""

from micropython import const

from .. import assets
from .utils import GUIAnimations, MAX_HISTORY_DEPTH

# Specter: goes through assets, which knows where files are kept
CONFIG_FILE = "/flash/ui_state_config.json"


class Context:
    MAIN       = const(0)
    DEVICE     = const(1)
    ADD_SEED   = const(2)
    SEED       = const(3)
    ADD_WALLET = const(4)
    WALLET     = const(5)


# Fast O(1) lookup: menu_id → Context constant
_MENU_CONTEXT = {
    "main":              Context.MAIN,
    "manage_settings":   Context.DEVICE,
    "settings":          Context.DEVICE,
    "security_settings": Context.DEVICE,
    "interfaces":        Context.DEVICE,
    "language_settings": Context.DEVICE,
    "theme_settings":    Context.DEVICE,
    "import_language":   Context.DEVICE,
    "import_theme":      Context.DEVICE,
    "wipe_device":       Context.DEVICE,
    "firmware_info":     Context.DEVICE,
    "sd_card":           Context.DEVICE,
    "smartcard":         Context.DEVICE,
    "add_seed":          Context.ADD_SEED,
    "generate_seed":     Context.ADD_SEED,
    "enter_seed_words":  Context.ADD_SEED,
    "manage_seedphrase": Context.SEED,
    "seed_management":   Context.SEED,
    "seed_detail":       Context.SEED,
    "set_passphrase":    Context.SEED,
    "show_seed_words":   Context.SEED,
    "store_to_smartcard": Context.SEED,
    "import_from_smartcard": Context.ADD_SEED,
    "clear_from_smartcard": Context.SEED,
    "store_to_sd":       Context.SEED,
    "import_from_sd":    Context.ADD_SEED,
    "clear_from_sd":     Context.SEED,
    "add_wallet":        Context.ADD_WALLET,
    "manage_wallet":     Context.WALLET,
    "wallet_info":       Context.WALLET,
    "wallet_menu":       Context.WALLET,
    "wallet_details":    Context.WALLET,
    "rename_wallet":     Context.WALLET,
    "connect_app":       Context.WALLET,
    "export":            Context.WALLET,
    "receive":           Context.WALLET,
    "address_qr":        Context.WALLET,
    "signing":           Context.WALLET,
    "xpub_export":       Context.WALLET,
}

class UIState:
    class Snapshot:
        def __init__(self, menu_id, context=None, seed=None, wallet=None, out_anim=None):
            self.menu_id = menu_id
            self.context = context
            self.seed = seed
            self.wallet = wallet
            self.anim = out_anim

    def _set_to_main(self):
        self.current_menu_id = "main"
        self.active_context = Context.MAIN
        self.active_seed = None
        self.active_wallet = None

    def __init__(self):
        # stack of previous Snapshots (LIFO)
        self.history = []

        self._set_to_main()
        self.are_animations_enabled = True
        # The view class (widget type) to instantiate for the current menu.
        # None means fall back to the generic ActionScreen.
        self.view_class = None
        # Guard to detect if currently an animation is ongoing
        self._is_animating = False
        # used to store references to animations while they are running
        self._anim_refs = None
        # Tour state - loaded from config file
        self._run_tour_on_startup = self._load_tour_state()

    # Active selection helpers
    def set_active_seed(self, seed):
        self.active_seed = seed

    def set_active_wallet(self, wallet):
        self.active_wallet = wallet

    # Navigation helpers
    def push_menu(self, menu_id):
        #Infer context switches and animations and store in history for backward navigation
        if menu_id == self.current_menu_id:
            return None # already on this menu — refresh only, don't grow history
        
        if len(self.history) >= MAX_HISTORY_DEPTH:
            self.history.pop(0)  # drop oldest before appending to stay within cap

        from_ctx = self.active_context
        to_ctx = _MENU_CONTEXT.get(menu_id, from_ctx)  # default to current context if unknown menu_id
        out_anim = self.forward_transition_type(from_ctx, to_ctx)

        self.history.append(UIState.Snapshot(
            self.current_menu_id,
            context=from_ctx,
            seed=self.active_seed,
            wallet=self.active_wallet,
            out_anim=out_anim
        ))
        self.active_context = to_ctx
        self.current_menu_id = menu_id
        return out_anim

    def pop_menu(self):
        if self.history:
            snap = self.history.pop()
            self.current_menu_id = snap.menu_id
            self.active_context = snap.context
            self.active_seed = snap.seed
            self.active_wallet = snap.wallet
            in_anim = self.backward_transition_type(snap.anim)
            return in_anim
        
        # e.g. if pressing "back" often after history got truncated by MAX_HISTORY_DEPTH
        self._set_to_main()
        return None

    def forward_transition_type(self, from_ctx, to_ctx):
        # Forward navigation — animation type determined by destination
        if from_ctx == to_ctx:
            return GUIAnimations.horizontal_slide_in
        if to_ctx == Context.DEVICE:
            return GUIAnimations.horizontal_push_in
        if to_ctx in (Context.ADD_SEED, Context.SEED, Context.ADD_WALLET, Context.WALLET):
            return GUIAnimations.vertical_slide_in
        return None  # fallback: unknown → just appear, no animation


    def backward_transition_type(self, forward_transition_type):
        # Backward navigation — reverse of forward animation
        if forward_transition_type == GUIAnimations.horizontal_slide_in:
            return GUIAnimations.horizontal_slide_out
        if forward_transition_type == GUIAnimations.horizontal_push_in:
            return GUIAnimations.horizontal_push_out
        if forward_transition_type == GUIAnimations.vertical_slide_in:
            return GUIAnimations.vertical_slide_out
        return None  # fallback: just disappear, no animation


    def clear_history(self, preserve_selection=False):
        if len(self.history) > 0 and self.current_menu_id != "main":
            anim = self.backward_transition_type(self.forward_transition_type(Context.MAIN, self.active_context))
        else:
            anim = None
        active_seed = self.active_seed
        active_wallet = self.active_wallet
        self.history.clear()
        self._set_to_main()
        if preserve_selection:
            self.active_seed = active_seed
            self.active_wallet = active_wallet
        return anim

    @property
    def is_run_tour_on_startup(self):
        """Whether the guided tour should run on startup."""
        return self._run_tour_on_startup
    
    def set_tour_completed(self):
        """Mark the tour as completed and persist the state."""
        self._run_tour_on_startup = False
        self._save_tour_state()
    
    def reset_tour_completed(self):
        """Reset tour state to run again on next startup (for testing)."""
        self._run_tour_on_startup = True
        self._save_tour_state()
    
    def _load_tour_state(self):
        """Load tour completion state from config file."""
        try:
            config = assets.load_settings(CONFIG_FILE)
            return not config.get("tour_completed", False)
        except OSError:
            # File doesn't exist - first run, show tour
            return True
    
    def _save_tour_state(self):
        """Save tour completion state to config file."""
        config = {"tour_completed": not self._run_tour_on_startup}
        assets.save_settings(CONFIG_FILE, config)

