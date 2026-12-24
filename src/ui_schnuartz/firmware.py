"""Connects the draft to the firmware"""
from io import BytesIO
import os

import lvgl as lv

import platform
from embit.liquid.networks import NETWORKS
from hosts import HostError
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
    "scan_seed": ("import_seed", {"host": "QRHost"}),
    "smartcard": ("save_seed", {}),
    "store_seed": ("save_seed", {}),
    "store_to_sd_card": ("save_seed", {"place": "sd"}),
    "backup": ("show_seed", {}),
    "manage_backups": ("storage", {}),
    "bip85": ("run_app", {"name": "bip85"}),
    # requests
    "scan": ("process_host", {"host": "QRHost"}),
    "sign_message": ("process_host", {"host": "QRHost"}),
    # wallets
    "advanced_details": ("wallet_info", {}),
    "cosigners": ("wallet_info", {}),
    "export_qr": ("export_wallet", {}),
    "export_sd": ("export_wallet", {}),
    "export_multisig": ("export_wallet", {}),
    # device
    "locked": ("lock", {}),
    "change_network": ("select_network", {}),
}


class SchnuartzHome(SpecterGui):
    def __init__(self, state):
        self.prepare()
        self._timer = None
        # what the address screens show
        self.address_page = {"change": False, "start": 0, "address": "", "index": 0}
        state.ask = self.dispatch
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
        current = self.ui_state.current_menu_id
        if target == "scan" and (
                current in ("seed_management", "add_seed") or not self.device_state.loaded_seeds):
            target = "scan_seed"
        elif target == "backup" and current != "seed_detail":
            target = "manage_backups"
        elif target in ("receive", "change_addresses") and current != "receive":
            self.address_page["change"] = target == "change_addresses"
            self.address_page["start"] = 0
            target = target_menu_id = "receive"
        if target in (None, "back") or (target in _VIEW_MAP and target not in ACTIONS):
            return super().navigate_to(target_menu_id, target_seed, target_wallet)
        self.dispatch(
            target,
            seed=self.device_state.active_seed,
            wallet=self.device_state.active_wallet,
        )


Home.install(SchnuartzHome)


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
        "pressed": color(colors.ACCENT_DARK),
        "neutral": color(colors.NEUTRAL),
        "warning": color(colors.WARNING),
        "danger": color(colors.DANGER),
        "success": color(colors.SUCCESS),
        "dark": themes.mode == ColorMode.DARK,
        "radius": 10,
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
        specter.state.set_active_seed(seed)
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
        gone = False
        if state.active_seed is None or state.active_seed not in state.loaded_seeds:
            gone = state.active_seed is not None
            state.set_active_seed(specter.loaded)
        if state.active_wallet is None or state.active_wallet not in state.registered_wallets:
            gone = gone or state.active_wallet is not None
            state.set_active_wallet(state.get_default_wallet())

        def valid(seed, wallet):
            return (seed is None or seed in state.loaded_seeds) and (
                wallet is None or wallet in state.registered_wallets)

        ui_state.history[:] = [
            s for s in ui_state.history if valid(s.seed, s.wallet)]
        for snapshot in ui_state.history:
            # "back" to a screen from before the first key was loaded
            snapshot.seed = snapshot.seed or state.active_seed
            snapshot.wallet = snapshot.wallet or state.active_wallet
        about_key = ui_state.active_context in (Context.SEED, Context.WALLET)
        if gone and about_key and ui_state.current_menu_id not in ("seed_management", "wallet_menu"):
            home.go("main")
        else:
            # the screens read their data only when they are built
            home.go(ui_state.current_menu_id)


def install():
    skin.install()


def gui_class(base):
    return make_gui(base, skin, SchnuartzHome)


def specter_class(base):
    class SchnuartzSpecter(make_specter(base, Draft, skin)):

        # ------------------------------------------------------------- keys

        async def do_create_seed(self, label=None, mnemonic=None, **kwargs):
            """Starts with the phrase whose fingerprint was already shown"""
            from embit import bip39
            from helpers import fix_mnemonic, gen_mnemonic

            first = [mnemonic]

            def generator(num_words):
                if first and first[0] and len(first[0].split()) == num_words:
                    return first.pop()
                return gen_mnemonic(num_words)

            words = await self.gui.new_mnemonic(generator, bip39.WORDLIST, fix_mnemonic)
            if words is None:
                return
            self.keystore.set_mnemonic(words, "")
            self.add_seed(words, label, backed_up=False)

        async def do_use_words(self, mnemonic, label=None, **kwargs):
            """Phrase from the keyboard screen of the draft"""
            self.gui.show_loader(title="Generating keys...")
            self.keystore.set_mnemonic(mnemonic, "")
            self.add_seed(mnemonic, label)

        async def do_add_passphrase(self, seed, passphrase, **kwargs):
            """Adds an entry, the one without the passphrase stays"""
            self.gui.show_loader(title="Generating keys...")
            new = Seed(seed.label, seed.mnemonic, None, seed.is_backed_up, passphrase)
            self.use_seed(new)
            for known in self.state.loaded_seeds:
                if known.raw_fingerprint == new.raw_fingerprint:
                    self.defaults.pop(new, None)
                    self.state.registered_wallets[:] = [
                        w for w in self.state.registered_wallets if w.seed is not new]
                    self.use_seed(known)
                    new = known
                    break
            else:
                self.state.loaded_seeds.append(new)
            Draft.seed_added(self, new)

        # ---------------------------------------------------------- wallets

        async def do_process_host(self, host, **kwargs):
            before = list(self.state.registered_wallets)
            await super().do_process_host(host, **kwargs)
            self.select_new_wallet(before, "main")

        def select_new_wallet(self, before, target):
            for wallet in self.state.registered_wallets:
                if not wallet.default and wallet not in before:
                    if wallet.seed is not None:
                        self.state.set_active_seed(wallet.seed)
                    self.state.set_active_wallet(wallet)
                    self.gui.home.go(target)
                    return True
            return False

        async def do_rename_wallet(self, wallet, **kwargs):
            await super().do_rename_wallet(wallet, **kwargs)
            self.gui.home.go(self.gui.home.ui_state.current_menu_id)

        async def do_share_wallet(self, app, method, wallet=None, seed=None, **kwargs):
            if method == "USB":
                await self.gui.alert(
                    "Export via USB",
                    "\n\nSwitch USB on in the interface settings and connect the "
                    "device to the computer. %s asks the device for what it "
                    "needs." % app)
            elif method == "SD Card":
                await self.do_export_wallet(wallet, seed)
            else:
                await self.do_connect_app(wallet, seed)
            if wallet is not None:
                wallet.mark_shared(app)

        async def do_show_xpub(self, path, seed=None, **kwargs):
            self.activate(seed=seed)
            for app in self.apps:
                if app.name == "xpub":
                    await app.show_xpub(path, self.gui.show_screen())

        async def do_create_wallet(self, name, threshold=None, signers=(), seed=None, **kwargs):
            """
            Builds the descriptor and hands it to the wallets app, which shows
            it and asks for a confirmation like for any imported wallet.
            """
            self.activate(seed=seed)
            active = self.loaded
            net = NETWORKS[self.network]
            coin = net["bip32"]

            def key(path):
                return "[%s%s]%s/{0,1}/*" % (
                    self.loaded.fingerprint, path[1:],
                    self.keystore.get_xpub(path).to_base58(net["xpub"]))

            self.gui.show_loader(title="Deriving the key...")
            if threshold is None:
                known = [str(w.descriptor) for w in self.wallets_app.wallets]
                parse = self.wallets_app.WalletClass.parse
                account = 0
                while True:
                    descriptor = "wpkh(%s)" % key("m/84h/%dh/%dh" % (coin, account))
                    if str(parse(descriptor).descriptor) not in known:
                        break
                    account += 1
            else:
                if not 0 < threshold <= len(signers):
                    raise HostError(
                        "The threshold has to be between 1 and the number of signers.")
                keys = []
                try:
                    for fingerprint in signers:
                        for signer in self.state.loaded_seeds:
                            if signer.fingerprint == fingerprint:
                                break
                        else:
                            raise HostError(
                                "The key %s is not loaded.\n\nTo use keys of other "
                                "devices, scan the wallet descriptor instead." % fingerprint)
                        self.use_seed(signer)
                        keys.append(key("m/48h/%dh/0h/2h" % coin))
                finally:
                    self.use_seed(active)
                descriptor = "wsh(sortedmulti(%d,%s))" % (threshold, ",".join(keys))
            await self.add_descriptor(name, descriptor, "main")

        async def add_descriptor(self, name, descriptor, target):
            before = list(self.state.registered_wallets)
            data = "addwallet %s&%s" % (name.replace("&", " ").strip() or "Wallet", descriptor)
            await self.process_host_request(BytesIO(data.encode()), popup=False)
            return self.select_new_wallet(before, target)

        # ---------------------------------------------------------- SD card

        async def do_open_sd_file(self, name, kind, label=None, **kwargs):
            files = self.state.storage
            path = files.sd_root + "/" + name
            if kind == files.SD_SEED:
                if files.sd_prefix is not None and name.startswith(files.sd_prefix):
                    await self.keystore.load_mnemonic(path)
                    self.add_seed(self.keystore.mnemonic, label)
                else:
                    await self.with_sd_file(path, self.import_mnemonic_from)
                    self.reconcile()
                    # the file name says more than "Key 2"
                    if self.loaded is not None and self.loaded.label.startswith("Key "):
                        self.loaded.label = label or self.loaded.label
                self.gui.home.go("seed_detail")
            elif kind == files.SD_WALLET:
                wallet = files.read_wallet(name)
                if wallet is None:
                    raise HostError("Can't read the wallet descriptor.")
                await self.add_descriptor(wallet[0] or label, wallet[1], "wallet_info")
            else:
                async def process(host):
                    await self.do_process_host("SDHost", seed=self.state.active_seed)

                await self.with_sd_file(path, process)

        async def with_sd_file(self, path, fn):
            """Runs fn(host) without asking for the file, it was already selected"""
            host = self.find_host("SDHost")
            if host is None or not host.is_enabled:
                raise HostError("This interface is not available or switched off.")

            async def select_file(extensions):
                return path

            host.select_file = select_file
            try:
                await fn(host)
            finally:
                del host.select_file

        async def do_import_all_sd(self, **kwargs):
            files = self.state.storage
            entries = files.list_sd_entries()
            skipped = []
            for wanted in (files.SD_SEED, files.SD_WALLET):
                for entry in entries:
                    if entry["kind"] != wanted or entry.get("imported"):
                        continue
                    try:
                        await self.do_open_sd_file(
                            entry["name"], entry["kind"], entry["label"])
                    except Exception as e:
                        skipped.append("%s: %s" % (entry["label"], e))
            if skipped:
                await self.gui.alert("Not imported", "\n\n" + "\n\n".join(skipped))
            self.gui.home.go("main")

        async def do_delete_sd_file(self, name, **kwargs):
            if not await self.gui.prompt(
                    "Delete file?", "\n\n%s\n\nThis can not be undone." % name):
                return
            with platform.sdcard:
                os.remove(self.state.storage.sd_root + "/" + name)

    return SchnuartzSpecter
