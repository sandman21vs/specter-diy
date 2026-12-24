"""Connects the draft to the firmware"""
import lvgl as lv

import ui
from ui.bridge.gui import Home, make_gui
from ui.bridge.skin import Skin
from ui.bridge.specter import make_specter

from .basic.specter_gui import SpecterGui, _VIEW_MAP
from .basic.theming import ThemeManager, get_color, SpecterColorPalette, ColorMode
from .basic.ui_state import Context
from .basic.utils import GUI_REFRESH_MS
from .state import DeviceState, Seed, Wallet

# menu id -> (what the firmware does, fixed arguments)
ACTIONS = {
    # keys
    "import_from_qr": ("import_seed", {"host": "QRHost"}),
    "import_from_keyboard": ("type_seed", {}),
    "import_from_smartcard": ("load_seed", {}),
    "import_from_sd": ("import_seed_sd", {}),
    "import_from_flash": ("load_seed", {}),
    "import_from_nfc": ("import_seed_nfc", {}),
    "show_seedphrase": ("show_seed", {}),
    "backup_seed": ("backup_seed", {}),
    "store_to_smartcard": ("save_seed", {}),
    "store_to_sd": ("save_seed", {"place": "sd"}),
    "store_to_flash": ("save_seed", {"place": "flash"}),
    "clear_from_smartcard": ("delete_saved", {}),
    "clear_from_sd": ("delete_saved", {"place": "sd"}),
    "clear_from_flash": ("delete_saved", {"place": "flash"}),
    "clear_all_storage": ("storage", {}),
    "derive_bip85": ("run_app", {"name": "bip85"}),
    # requests
    "scan_qr": ("process_host", {"host": "QRHost"}),
    "load_from_sd": ("process_host", {"host": "SDHost"}),
    "sign_message": ("process_host", {"host": "QRHost"}),
    # wallets
    "import_wallet_from_qr": ("process_host", {"host": "QRHost"}),
    "import_wallet_from_sd": ("process_host", {"host": "SDHost"}),
    "create_custom_wallet": ("run_app", {"name": "xpub"}),
    "view_addresses": ("show_addresses", {}),
    "manage_wallet_descriptor": ("wallet_info", {}),
    "change_network": ("select_network", {}),
    "export_wallet": ("export_wallet", {}),
    "connect_sparrow": ("connect_app", {}),
    "connect_nunchuck": ("connect_app", {}),
    "connect_bluewallet": ("connect_app", {}),
    "connect_other": ("connect_app", {}),
    # device
    "locked": ("lock", {}),
    "change_pin": ("change_pin", {}),
    "wipe_device": ("wipe", {}),
    "choose_interface": ("choose_interface", {}),
    "about": ("about", {}),
    "communication": ("communication", {}),
    "internal_flash": ("storage", {}),
    "smartcard": ("storage", {}),
    "sdcard": ("storage", {}),
    "backup_to_sd": ("save_seed", {"place": "sd"}),
    "restore_from_sd": ("import_seed_sd", {}),
    "remove_backup_from_sd": ("delete_saved", {"place": "sd"}),
}


class MarcoHome(SpecterGui):
    def __init__(self, state):
        self.prepare()
        self._timer = None
        state.ask = self.dispatch
        Seed.on_change = lambda seed: self.dispatch("apply_seed", seed=seed)
        Wallet.on_rename = lambda wallet: self.dispatch("rename_wallet", wallet=wallet)
        super().__init__(state)

    def post_init(self):
        # also runs when the language or the theme changes
        self.navigate_to(self.ui_state.current_menu_id)
        if self._timer is None:
            self._timer = lv.timer_create(self._tick, GUI_REFRESH_MS, None)

    def _tick(self, timer):
        if self.visible and self.app_screen and not self.ui_state._is_animating:
            self.app_screen.refresh_battery()

    def navigate_to(self, target_menu_id=None, target_seed="unset", target_wallet="unset"):
        if self.ui_state._is_animating:
            return
        target = target_menu_id
        if target in (None, "back") or (target in _VIEW_MAP and target not in ACTIONS):
            return super().navigate_to(target_menu_id, target_seed, target_wallet)
        if self.ui_state.active_context == Context.ADD_WALLET and target in (
                "import_from_qr", "import_from_sd"):
            target = target.replace("import_", "import_wallet_")
        self.dispatch(
            target,
            seed=self.ui_state.active_seed if target_seed == "unset" else target_seed,
            wallet=self.ui_state.active_wallet if target_wallet == "unset" else target_wallet,
        )

    def go(self, target):
        """Navigation that was not started by a tap: no animation"""
        animations = self.ui_state.are_animations_enabled
        self.ui_state.are_animations_enabled = False
        try:
            self.navigate_to(target)
        finally:
            self.ui_state.are_animations_enabled = animations


Home.install(MarcoHome)


def _palette():
    themes = ThemeManager.get_instance()
    colors = SpecterColorPalette

    def color(index):
        return get_color(index)[0]

    return {
        "background": color(colors.CANVAS),
        "text": color(colors.INK),
        "primary": color(colors.PRIMARY),
        "button": color(colors.QUATERNARY),
        "pressed": color(colors.PRIMARY),
        "neutral": color(colors.NEUTRAL),
        "warning": color(colors.WARNING),
        "danger": color(colors.DANGER),
        "success": color(colors.SUCCESS),
        "dark": themes.mode == ColorMode.DARK,
        "radius": 16,
        "border": 0,
    }


skin = Skin(_palette)


class Draft:
    ACTIONS = ACTIONS

    @staticmethod
    def make_state(specter):
        return DeviceState(specter)

    @staticmethod
    def make_seed(label, mnemonic, fingerprint, backed_up):
        return Seed(label, mnemonic, fingerprint, backed_up)

    @staticmethod
    def make_wallet(facts, real, seed, network, default):
        return Wallet(facts, real, seed, network, default)

    @staticmethod
    def seed_added(specter, seed):
        if specter.gui.home is not None:
            specter.gui.home.go("main")

    @staticmethod
    def check_selection(specter):
        """Nothing on the screens may point to a key or wallet that is gone"""
        home = specter.gui.home
        if home is None:
            return
        state, ui_state = specter.state, home.ui_state
        state.forget_cache()

        def valid(seed, wallet):
            return (seed is None or seed in state.loaded_seeds) and (
                wallet is None or wallet in state.registered_wallets)

        ui_state.history[:] = [
            s for s in ui_state.history if valid(s.seed, s.wallet)]
        if not valid(ui_state.active_seed, ui_state.active_wallet):
            home.go("main")


def install():
    skin.install()


def gui_class(base):
    return make_gui(base, skin, MarcoHome)


def specter_class(base):
    class MarcoSpecter(make_specter(base, Draft, skin)):
        async def do_connect_app(self, **kwargs):
            await super().do_connect_app(**kwargs)
            self.gui.home.go(None)

        async def do_remove_seed(self, **kwargs):
            await super().do_remove_seed(**kwargs)
            if not self.state.loaded_seeds:
                # most menus are about a key
                self.gui.home.go("main")

        async def do_process_host(self, host, **kwargs):
            context = self.gui.home.ui_state.active_context
            before = len(self.state.registered_wallets)
            await super().do_process_host(host, **kwargs)
            if context == Context.ADD_WALLET and len(self.state.registered_wallets) > before:
                self.gui.home.go("main")

    return MarcoSpecter
