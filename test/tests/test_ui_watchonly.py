"""Imported wallets have to show up in the lists of the draft interfaces"""
from binascii import hexlify
from io import BytesIO
from unittest import TestCase

from embit import bip32, bip39
from embit.liquid.networks import NETWORKS

from apps.wallets.wallet import Wallet
from ui.bridge import live
import ui_marco.state as marco
import ui_schnuartz.state as schnuartz
from ui_marco.basic.components.wallet_dropup import WalletDropUp
from ui_schnuartz.screens import wallet_menu

MNEMONICS = {
    "A": "abandon " * 11 + "about",
    "B": "zoo " * 11 + "wrong",
    # never loaded
    "C": "legal winner thank year wave sausage worth useful legal winner thank yellow",
}
PATH = "m/84h/1h/0h"


def root(name):
    return bip32.HDKey.from_seed(bip39.mnemonic_to_seed(MNEMONICS[name]))


def key(name, origin=True):
    r = root(name)
    xpub = r.derive(PATH).to_public().to_base58(NETWORKS["test"]["xpub"])
    fp = hexlify(r.child(0).fingerprint).decode()
    return ("[%s%s]" % (fp, PATH[1:]) if origin else "") + xpub + "/{0,1}/*"


class Keystore:
    def __init__(self, name):
        self.fingerprint = root(name).child(0).fingerprint

    def owns(self, k):
        return k.fingerprint == self.fingerprint


class DropUpWithoutScreen(WalletDropUp):
    device_state = None

    def t(self, name):
        return name


class WatchOnlyTest(TestCase):
    def make_state(self, draft, loaded="AB"):
        """State with these keys loaded, everything imported with the first"""
        state = draft.DeviceState(None)
        for name in loaded:
            state.loaded_seeds.append(draft.Seed(
                name, MNEMONICS[name], Keystore(name).fingerprint))
        first = state.loaded_seeds[0]

        def add(label, descriptor, default=False):
            real = Wallet.parse(label + "&" + descriptor)
            real.keystore = Keystore(loaded[0])
            state.registered_wallets.append(draft.Wallet(
                live.wallet_facts(real), real, None if default else first,
                "testnet", default))

        add("Default", "wpkh(%s)" % key("A"), True)
        add("own", "pkh(%s)" % key("A"))
        add("of B", "wpkh(%s)" % key("B"))
        add("shared", "wsh(sortedmulti(2,%s,%s))" % (key("A"), key("C")))
        add("watch", "wpkh(%s)" % key("C"))
        add("watch no origin", "wpkh(%s)" % key("C", False))
        add("watch multisig", "wsh(sortedmulti(1,%s))" % key("C", False))
        secret = root("C").derive(PATH).to_base58(NETWORKS["test"]["xprv"])
        add("private", "wpkh(%s/{0,1}/*)" % secret)
        return state

    def test_watch_only_flag(self):
        for draft in (marco, schnuartz):
            state = self.make_state(draft)
            names = [w.label for w in state.registered_wallets if state.is_watch_only(w)]
            self.assertEqual(names, ["watch", "watch no origin", "watch multisig"])

    def test_marco_lists_every_wallet(self):
        dropup = DropUpWithoutScreen()
        DropUpWithoutScreen.device_state = self.make_state(marco)
        groups = dropup._get_raw_DropUpGroups()
        listed = [w.label for g in groups for w in g.items]
        for wallet in dropup.device_state.registered_wallets:
            self.assertTrue(wallet.label in listed)
        self.assertEqual(groups[-1].heading, "WALLET_GROUP_WATCH_ONLY")
        self.assertEqual(
            sorted(w.label for w in groups[-1].items),
            ["watch", "watch multisig", "watch no origin"])

    def test_schnuartz_lists_watch_only_with_every_key(self):
        state = self.make_state(schnuartz)
        a, b = state.loaded_seeds
        watch = ["watch", "watch no origin", "watch multisig"]
        self.assertEqual([w.label for w in state.wallets_for_seed(a)],
                         ["Default", "own", "shared"] + watch + ["private"])
        self.assertEqual([w.label for w in state.wallets_for_seed(b)],
                         ["Default", "of B"] + watch)

    def test_schnuartz_groups(self):
        state = self.make_state(schnuartz)
        wallets = state.wallets_for_seed(state.loaded_seeds[0])
        translate = wallet_menu._tr
        # translations need a running interface
        wallet_menu._tr = lambda name: name
        try:
            groups = wallet_menu._build_grouped(wallets, state.is_watch_only)
        finally:
            wallet_menu._tr = translate
        listed = [w for _, subs in groups for _, ws in subs for w in ws]
        self.assertEqual(len(listed), len(wallets))
        self.assertEqual(groups[-1][0], "SCHN_WATCH_ONLY")
        self.assertEqual(
            sorted(w.label for _, ws in groups[-1][1] for w in ws),
            ["watch", "watch multisig", "watch no origin"])

    def test_not_watch_only_once_the_key_is_loaded(self):
        for draft in (marco, schnuartz):
            state = self.make_state(draft, "A")
            wallet = [w for w in state.registered_wallets if w.label == "of B"][0]
            self.assertTrue(state.is_watch_only(wallet))
            state.loaded_seeds.append(draft.Seed(
                "B", MNEMONICS["B"], Keystore("B").fingerprint))
            self.assertFalse(state.is_watch_only(wallet))


class AddressOwnerTest(TestCase):
    """An address belongs to the key that has it, not to the active one"""

    def setUp(self):
        from apps.wallets.manager import WalletManager
        from ui.bridge.specter import make_specter

        class Base:
            def __init__(self):
                pass

        class Gui:
            def show_loader(self, *args, **kwargs):
                pass

        class App(WalletManager):
            network = "test"

            def __init__(self):
                pass

        self.state = WatchOnlyTest.make_state(self, marco)
        # the first key imported the wallet of the second one there
        self.imported = [w for w in self.state.registered_wallets if w.label == "of B"]
        self.state.registered_wallets[:] = []
        class Specter(make_specter(Base, None, None)):
            def __init__(self):
                pass

        self.specter = Specter()
        self.specter.gui = Gui()
        self.specter.state = self.state
        self.specter.apps = []
        self.a, self.b = self.state.loaded_seeds
        self.specter.loaded = self.a
        self.wallets = {}
        for seed in (self.a, self.b):
            self.wallets[seed.label] = Wallet.parse("w&wpkh(%s)" % key(seed.label))
        self.specter.defaults = {self.a: self.wallets["A"], self.b: self.wallets["B"]}

        class Holder:
            manager = App()

        Holder.manager.wallets = []
        self.specter.apps = [Holder()]

    def owner(self, text):
        return self.specter.find_address_owner(BytesIO(text.encode()))

    def address(self, name, index=0, branch=0, network="test"):
        return self.wallets[name].get_address(index, network, branch)[0]

    def test_owner(self):
        self.assertTrue(self.owner(self.address("A")) is self.a)
        self.assertTrue(self.owner(self.address("B")) is self.b)
        self.assertTrue(self.owner(self.address("B", 7, 1)) is self.b)
        self.assertTrue(self.owner(self.address("B", 99)) is self.b)

    def test_imported_wallet(self):
        self.state.registered_wallets[:] = self.imported
        self.assertTrue(self.owner(self.address("B")) is self.a)

    def test_forms(self):
        address = self.address("B", 3)
        for text in ("bitcoin:%s", "%s?index=3", "bitcoin:%s?amount=0.1", "%s\n"):
            self.assertTrue(self.owner(text % address) is self.b)
        self.assertTrue(self.owner(address.upper()) is self.b)
        self.assertTrue(self.owner("BITCOIN:" + address.upper()) is self.b)

    def test_nobody(self):
        self.assertTrue(self.owner(self.address("B", 100)) is None)
        self.assertTrue(self.owner(self.address("B", network="main")) is None)
        for text in ("", "sign cHNidP8=", "wsh(multi(1,xpub))", "hello?index=1"):
            self.assertTrue(self.owner(text) is None)
        self.assertTrue(self.specter.find_address_owner(BytesIO(b"psbt\xff\x00\xfe")) is None)
