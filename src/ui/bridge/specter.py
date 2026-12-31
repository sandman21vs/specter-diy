"""Runs what a draft interface asks for with the existing firmware code"""

import os

import platform
from embit import bip39
from embit.liquid.networks import NETWORKS
from apps.wallets.manager import ADDRESS_SEARCH_STEP
from gui.screens import Alert, InputScreen, Menu, Prompt
from helpers import fix_mnemonic
from hosts import HostError
from platform import reboot
import ui

from . import live


def make_specter(base, draft, skin):
    """
    draft is the module of the interface. It provides:
    - ACTIONS: {menu id: (method name without do_, arguments)}
    - make_state(specter): the device state object of the draft
    - make_seed(label, mnemonic, fingerprint, backed_up)
    - make_wallet(facts, wallet, seed, network, default)
    """

    class BridgeSpecter(base):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            # seed object whose key is in the keystore right now
            self.loaded = None
            # default wallet of every seed
            self.defaults = {}
            self.state = draft.make_state(self)
            self.current_menu = self.mainmenu

        # ---------------------------------------------------------- main loop

        async def initmenu(self):
            return await self.mainmenu()

        async def mainmenu(self):
            for host in self.hosts:
                # requests that arrive on their own need a key to work with
                if host.button or self.loaded is not None:
                    if not host.enabled:
                        await host.enable()
                else:
                    await host.disable()
            action, args = await self.gui.show_home(self.state)
            skin.use_theme()
            try:
                await self.run(action, args)
            except Exception as e:
                await self.handle_exception(e, None)
            try:
                self.reconcile()
                draft.check_selection(self)
            except Exception as e:
                await self.handle_exception(e, None)
            self.gui.hide_loader()
            return self.mainmenu

        async def run(self, action, args):
            if action in draft.ACTIONS:
                action, extra = draft.ACTIONS[action]
                args = dict(args)
                args.update(extra)
            handler = getattr(self, "do_" + action, None)
            if handler is None:
                await self.do_not_available(action)
            else:
                await handler(**args)

        async def do_not_available(self, action="", **kwargs):
            name = action.replace("_", " ")
            await self.gui.alert(
                "Not available yet",
                "\n\n%s\n\nThis part of the interface has no counterpart in "
                "the firmware yet." % (name[:1].upper() + name[1:]),
            )

        # ------------------------------------------------------ keys in memory

        @property
        def wallets_app(self):
            """Holds the wallets, bitcoin and liquid ones have their own"""
            for app in self.apps:
                manager = getattr(app, "manager", None)
                if hasattr(manager, "wallets"):
                    return manager

        def use_seed(self, seed):
            """Puts the key of this seed into the keystore"""
            if seed is None or (
                seed is self.loaded
                and self.keystore.mnemonic == seed.mnemonic
                and self.keystore.fingerprint == seed.raw_fingerprint
                and seed.applied == seed.secret()
            ):
                return
            secret = seed.secret()
            self.keystore.set_mnemonic(seed.mnemonic, secret)
            seed.applied = secret
            seed.raw_fingerprint = self.keystore.fingerprint
            self.loaded = seed
            self.init_apps()
            self.sync_wallets()

        def add_seed(self, mnemonic, label=None, backed_up=True):
            """Registers the key that was just put into the keystore"""
            fingerprint = self.keystore.fingerprint
            for seed in self.state.loaded_seeds:
                if seed.raw_fingerprint == fingerprint:
                    self.loaded = seed
                    break
            else:
                if label is None:
                    label = "Key %d" % (len(self.state.loaded_seeds) + 1)
                seed = draft.make_seed(label, mnemonic, fingerprint, backed_up)
                self.state.loaded_seeds.append(seed)
                self.loaded = seed
            self.init_apps()
            self.sync_wallets()
            draft.seed_added(self, seed)
            return seed

        def reconcile(self):
            """
            Regular firmware code changes the key in the keystore directly: it
            can load another one, and saving one also drops its passphrase.
            Brings the keystore and the interface back in line.
            """
            mnemonic = self.keystore.mnemonic
            if mnemonic is None:
                return
            if self.loaded is None or self.loaded.mnemonic != mnemonic:
                self.add_seed(mnemonic)
            elif self.keystore.fingerprint != self.loaded.raw_fingerprint:
                self.use_seed(self.loaded)
            else:
                self.sync_wallets()

        def forget_key(self):
            """Nothing is loaded anymore"""
            for name in ("mnemonic", "root", "fingerprint", "slip77_key", "idkey"):
                setattr(self.keystore, name, None)
            self.wallets_app.wallets = []
            self.loaded = None

        def init_apps(self):
            if self.keystore.fingerprint is not None:
                super().init_apps()

        def sync_wallets(self):
            """Mirrors the wallets of the active key"""
            seed = self.loaded
            network = live.network_name(self.network)
            if not self.wallets_app.wallets:
                # the last one was deleted, this creates the default one again
                self.init_apps()
            real = list(self.wallets_app.wallets)
            default = None
            for wallet in real:
                if live.is_stored_default(wallet):
                    default = wallet
            if default is None:
                default = real[0]
            self.defaults[seed] = default
            shown = self.state.registered_wallets
            known = {}
            shared = None
            for item in list(shown):
                if item.default:
                    shared = item
                elif item.seed is seed:
                    known[item.key] = item
            if shared is None:
                shared = draft.make_wallet(
                    live.wallet_facts(default), default, None, network, True)
                shown.insert(0, shared)
            shared.net = network
            for wallet in real:
                if wallet is default:
                    continue
                facts = live.wallet_facts(wallet)
                key = facts["descriptor"]
                if key in known:
                    item = known.pop(key)
                    item.real = wallet
                    item.net = network
                elif any(not i.default and i.key == key for i in shown):
                    # another loaded key has the same wallet
                    continue
                else:
                    item = draft.make_wallet(facts, wallet, seed, network, False)
                    shown.append(item)
                item.label = item.saved_label = wallet.name
            for item in known.values():
                shown.remove(item)

        def activate(self, wallet=None, seed=None):
            """
            Loads the key that goes with the selection and returns the real
            wallet. Falls back to the active key and its default wallet.
            """
            if self.loaded is None:
                raise HostError("Load a key first.")
            if wallet is not None and not wallet.default:
                self.use_seed(wallet.seed)
                return wallet.real
            self.use_seed(seed or self.loaded)
            return self.defaults[self.loaded]

        def set_network(self, net):
            changed = net != self.network
            super().set_network(net)
            if self.loaded is None or not changed:
                return
            # wallets are stored per key and network
            self.state.registered_wallets[:] = [
                w for w in self.state.registered_wallets if w.default]
            active = self.loaded
            for seed in list(self.state.loaded_seeds):
                if seed is not active:
                    self.use_seed(seed)
            self.use_seed(active)
            self.sync_wallets()

        def set_mnemonic(self, mnemonic, password=""):
            """New key from any of the import screens"""
            self.keystore.set_mnemonic(mnemonic.strip(), password)
            seed = self.add_seed(self.keystore.mnemonic)
            if password:
                seed.applied = seed.passphrase = password
                seed.passphrase_active = True
            return self.mainmenu

        # -------------------------------------------------- requests from hosts

        async def process_host_request(self, stream, popup=True, appname=None, show_fn=None):
            if self.loaded is None:
                raise HostError("Load a key first.")
            at_home = self.gui.scr is self.gui.home
            if at_home:
                self.gui.prepare_popups()
            # Never swap the key under a screen that is working with it
            if appname is None and (at_home or not popup):
                self.pick_signer(stream)
            try:
                return await super().process_host_request(
                    stream, popup=popup, appname=appname, show_fn=show_fn)
            finally:
                if appname is None:
                    self.reconcile()
                    draft.check_selection(self)
                if at_home and popup:
                    self.gui.back_home(self.state)

        def pick_signer(self, stream):
            """Switches to the loaded key the request is about"""
            seeds = self.state.loaded_seeds
            if len(seeds) < 2:
                return
            try:
                owner = self.find_address_owner(stream)
                if owner is not None:
                    self.use_seed(owner)
                    return
                stream.seek(0)
                found = live.find_signers(stream, [s.raw_fingerprint for s in seeds])
            finally:
                stream.seek(0)
            if not found or seeds.index(self.loaded) in found:
                return
            self.use_seed(seeds[min(found)])

        def find_address_owner(self, stream):
            """
            The loaded key that has this address, None if there is none or if
            the data is something else. An address does not name its key, and
            the wallets app only looks through the wallets of the active one.
            """
            app = self.wallets_app
            text = stream.read(300)
            try:
                text = text.decode().strip()
            except Exception:
                return None
            if text[:8].lower() == "bitcoin:":
                text = text[8:]
            address = text.split("?")[0]
            if not app.is_address(address.encode()):
                return None
            address = app.normalize_address(address)
            target = app.decode_address(address)
            if not app.is_current_network(address, target):
                return None
            self.gui.show_loader(title="Looking for the address...")
            seeds = [self.loaded] + [
                s for s in self.state.loaded_seeds if s is not self.loaded]
            for seed in seeds:
                wallets = [self.defaults[seed]] if seed in self.defaults else []
                wallets += [w.real for w in self.state.registered_wallets
                            if not w.default and w.seed is seed]
                for wallet in wallets:
                    if live.has_address(wallet, target, ADDRESS_SEARCH_STEP):
                        return seed
            return None

        async def host_exception_handler(self, e):
            at_home = self.gui.scr is self.gui.home
            if at_home:
                self.gui.prepare_popups()
            await super().host_exception_handler(e)
            if at_home:
                self.gui.back_home(self.state)

        def find_host(self, name):
            for host in self.hosts:
                if type(host).__name__ == name:
                    return host

        async def do_process_host(self, host, **kwargs):
            """Scan or open a file and let the apps handle it"""
            host = self.find_host(host)
            if host is None or not host.is_enabled:
                raise HostError("This interface is not available or switched off.")
            if kwargs.get("seed") is not None:
                self.use_seed(kwargs["seed"])
            stream = await host.get_data()
            if stream is None:
                return
            res = await self.process_host_request(stream, popup=False)
            if res not in [True, False, None]:
                await host.send_data(*res)

        # -------------------------------------------------------- key actions

        async def do_apply_seed(self, seed, **kwargs):
            """The passphrase was changed or switched on or off"""
            self.gui.show_loader(title="Generating keys...")
            self.use_seed(seed)

        async def do_create_seed(self, label=None, **kwargs):
            mnemonic = await self.new_mnemonic()
            if mnemonic is None:
                return
            self.keystore.set_mnemonic(mnemonic, "")
            self.add_seed(mnemonic, label, backed_up=False)

        async def do_type_seed(self, **kwargs):
            mnemonic = await self.gui.recover(
                bip39.mnemonic_is_valid, bip39.find_candidates, fix_mnemonic)
            if mnemonic is not None:
                self.set_mnemonic(mnemonic)

        async def do_import_seed(self, host, **kwargs):
            host = self.find_host(host)
            if host is None or not host.is_enabled:
                raise HostError("This interface is not available or switched off.")
            await self.import_mnemonic_from(host)

        async def do_import_seed_nfc(self, **kwargs):
            await self.load_mnemonic_from_nfc()

        async def do_load_seed(self, **kwargs):
            """A key saved on this device, its SD card or the smartcard"""
            await self.keystore.load_mnemonic()

        async def do_import_seed_sd(self, **kwargs):
            """SD cards can hold encrypted keys and plain text files"""
            choice = await self.gui.menu(
                [(None, "What to load"),
                 (1, "Key saved by this device"),
                 (2, "Text file with a recovery phrase")],
                title="Load from SD card", last=(255, None))
            if choice == 1:
                await self.do_load_seed()
            elif choice == 2:
                await self.do_import_seed("SDHost")

        async def do_backup_seed(self, **kwargs):
            """Shows the first key that was never written down"""
            for seed in self.state.loaded_seeds:
                if not seed.is_backed_up:
                    return await self.do_show_seed(seed)

        def has_key_on_flash(self):
            keystore = self.keystore
            if not hasattr(keystore, "flashpath"):
                return False
            prefix = keystore.fileprefix(keystore.flashpath)
            return any(
                f[0].startswith(prefix) for f in os.ilistdir(keystore.flashpath))

        async def do_save_seed(self, seed=None, place=None, **kwargs):
            self.activate(seed=seed)
            seed = self.loaded
            name = await self.with_media(place, self.keystore.save_mnemonic)
            if name:
                seed.is_backed_up = True
                await self.gui.alert("Success!", "\n\nYour key is stored now.\n\nName: %s" % name)

        async def do_delete_saved(self, place=None, **kwargs):
            if await self.with_media(place, self.keystore.delete_mnemonic):
                await self.gui.alert("Success!", "\n\nThe stored key is deleted.")

        async def with_media(self, place, fn):
            """Runs fn without asking for the media, it was already selected"""
            keystore = self.keystore
            if place is None or not hasattr(keystore, "get_keypath"):
                return await fn()
            path = keystore.flashpath if place == "flash" else keystore.sdpath
            if place == "sd" and not platform.sdcard.is_present:
                raise HostError("SD card is not inserted")

            async def keypath(*args, **kwargs):
                return path

            keystore.get_keypath = keypath
            try:
                return await fn()
            finally:
                del keystore.get_keypath

        async def do_storage(self, **kwargs):
            if self.keystore.storage_button is None:
                return await self.do_not_available("storage")
            if self.loaded is None:
                return await self.do_load_seed()
            await self.keystore.storage_menu()

        async def do_show_seed(self, seed=None, **kwargs):
            self.activate(seed=seed)
            seed = self.loaded
            await self.keystore.show_mnemonic()
            seed.is_backed_up = True

        async def do_remove_seed(self, seed, **kwargs):
            """Removes a key from memory. Stored copies are not touched."""
            seeds = self.state.loaded_seeds
            if seed in seeds:
                seeds.remove(seed)
            self.defaults.pop(seed, None)
            self.state.registered_wallets[:] = [
                w for w in self.state.registered_wallets if w.seed is not seed]
            if seed is not self.loaded:
                return
            if seeds:
                self.gui.show_loader(title="Loading key...")
                self.use_seed(seeds[0])
            else:
                self.state.registered_wallets[:] = []
                self.forget_key()

        async def do_run_app(self, name, seed=None, **kwargs):
            self.activate(seed=seed)
            for app in self.apps:
                if app.name == name:
                    while await app.menu(self.gui.show_screen()):
                        pass
                    return
            await self.do_not_available(name)

        # ----------------------------------------------------- wallet actions

        async def do_show_addresses(self, wallet=None, seed=None, **kwargs):
            real = self.activate(wallet, seed)
            app = self.wallets_app
            show = self.gui.show_screen()
            self.gui.show_loader(title="Loading wallet...")
            cmd = await real.show(self.network, show)
            from apps.wallets.commands import DELETE, EDIT

            if cmd == EDIT:
                name = await show(InputScreen(
                    title="Enter new wallet name", note="", suggestion=real.name,
                    min_length=1, strip=True))
                if name:
                    real.name = name
                    real.save(self.keystore)
            elif cmd == DELETE:
                if await show(Prompt(
                    "Delete wallet?",
                    'You are deleting wallet "%s".\nAre you sure you want to do it?'
                    % real.name)):
                    app.delete_wallet(real)

        async def do_wallet_info(self, wallet=None, seed=None, **kwargs):
            from apps.wallets.screens import WalletInfoScreen

            real = self.activate(wallet, seed)
            keys = real.get_key_dicts(self.network)
            for key in keys:
                key["mine"] = self.keystore.owns(key["key"])
            await self.gui.show_screen()(
                WalletInfoScreen(real.name, real.full_policy, keys, real.is_complex))

        async def do_export_wallet(self, wallet=None, seed=None, **kwargs):
            real = self.activate(wallet, seed)
            await real.export_menu(self.gui.show_screen())

        async def do_connect_app(self, wallet=None, seed=None, **kwargs):
            """
            Single key wallets are paired with their master public key, anything
            else needs the whole descriptor.
            """
            real = self.activate(wallet, seed)
            show = self.gui.show_screen()
            if real.descriptor.is_pkh:
                for xpubs in self.apps:
                    if xpubs.name == "xpub":
                        path = "m/84h/%dh/0h" % NETWORKS[self.network]["bip32"]
                        for key in real.keys:
                            if key.origin is not None:
                                from embit.bip32 import path_to_str

                                path = path_to_str(key.origin.derivation)
                        await xpubs.show_xpub(path, show)
            else:
                await real.export_menu(show)
            if wallet is not None:
                wallet.has_been_synched = True
            if wallet is None or wallet.default:
                self.loaded.has_been_synched = True

        async def do_rename_wallet(self, wallet, **kwargs):
            real = self.activate(wallet)
            real.name = wallet.label
            real.save(self.keystore)
            wallet.saved_label = wallet.label

        async def do_remove_wallet(self, wallet, **kwargs):
            real = self.activate(wallet)
            if wallet.default:
                return
            self.wallets_app.delete_wallet(real)

        async def do_select_network(self, **kwargs):
            await self.select_network()

        # ----------------------------------------------------- device actions

        async def do_lock(self, **kwargs):
            await self.lock()
            await self.unlock()

        async def do_change_pin(self, **kwargs):
            await self.keystore.change_pin()

        async def do_about(self, **kwargs):
            await self.show_about()

        async def do_choose_interface(self, **kwargs):
            await ui.menu(self.gui, reboot)

        async def do_device_settings(self, **kwargs):
            await self.update_devsettings()

        async def do_communication(self, **kwargs):
            await self.communication_settings()

        async def do_wipe(self, **kwargs):
            if await self.gui.prompt(
                "Wiping the device will erase everything in the internal storage!",
                "This includes multisig wallet files, keys, apps data etc.\n\n"
                "But it doesn't include files stored on SD card or smartcard.\n\n"
                "Are you sure?",
            ):
                self.wipe()

        async def do_host_enabled(self, host, enabled, **kwargs):
            """Interface switches of the drafts"""
            name, host = host, self.find_host(host)
            if host is None or host.is_enabled == enabled:
                return
            host.settings["enabled"] = enabled
            host.save_settings(self.keystore)
            if name != "USBHost":
                return
            if enabled:
                platform.enable_usb()
            else:
                platform.disable_usb()
            if await self.gui.prompt(
                "Reboot required!",
                "Settings have been updated and will become active after reboot.\n\n"
                "Do you want to reboot now?",
            ):
                reboot()

    return BridgeSpecter
