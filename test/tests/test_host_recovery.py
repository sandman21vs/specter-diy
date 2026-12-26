"""Limits of the fixes for locked hosts, corrupt wallets and stream prefixes"""
import asyncio
from io import BytesIO
from unittest import TestCase

from apps.wallets.manager import ADD_WALLET
from specter import Specter
from .util import clear_testdir, get_keystore, get_wallets_app


class FakeHost:
    def __init__(self, button):
        self.button = button
        self.enabled = False

    def load_settings(self, keystore):
        pass

    async def enable(self):
        self.enabled = True

    async def disable(self):
        self.enabled = False


class FakeKeystore:
    settings_key = b"key"

    def lock(self):
        pass

    async def unlock(self):
        pass

    def load_aead(self, path, key):
        return (b"{}", b"")


class HostRecoveryTest(TestCase):
    def setUp(self):
        clear_testdir()
        self.keystore = get_keystore(mnemonic="abandon " * 11 + "about", password="")

    def tearDown(self):
        clear_testdir()

    def get_manager(self):
        return get_wallets_app(self.keystore, "test").manager

    def test_usb_waits_for_the_main_menu(self):
        qr, usb = FakeHost("Scan QR code"), FakeHost(None)
        specter = Specter(gui=None, keystores=[], hosts=[qr, usb], apps=[],
                          settings_path="testdir/hosts")
        specter.SETTINGS_DIR = "testdir/hosts"
        specter.keystore = FakeKeystore()
        asyncio.run(specter.lock())
        asyncio.run(specter.unlock())
        self.assertTrue(qr.enabled)
        self.assertFalse(usb.enabled)

    def add_second(self, manager):
        xpub = self.keystore.get_xpub("m/84h/1h/1h").to_base58(
            manager.Networks["test"]["xpub"])
        manager.add_wallet(manager.parse_wallet("Second&wpkh(%s)" % xpub))

    def test_corrupt_default_wallet_comes_back(self):
        manager = self.get_manager()
        self.add_second(manager)
        with open(manager.path + "/0/descriptor", "wb") as f:
            f.write(b"corrupted")
        names = [w.name for w in self.get_manager().wallets]
        self.assertEqual(names, ["Default", "Second"])

    def test_no_wallet_is_deleted_when_memory_runs_out(self):
        manager = self.get_manager()
        self.add_second(manager)

        class NoMemory:
            @classmethod
            def from_path(cls, path, keystore):
                raise MemoryError()

        manager.WalletClass = NoMemory
        with self.assertRaises(MemoryError):
            manager.load_wallets()
        names = [w.name for w in self.get_manager().wallets]
        self.assertEqual(names, ["Default", "Second"])

    def test_deleted_default_wallet_stays_deleted(self):
        manager = self.get_manager()
        self.add_second(manager)
        manager.delete_wallet(manager.wallets[0])
        names = [w.name for w in self.get_manager().wallets]
        self.assertEqual(names, ["Second"])

    def test_commands_of_other_apps(self):
        manager = self.get_manager()
        for data in (b"signmessage m/84h/0h ascii:Q&A", b"setlabel A&B",
                     b"signmessage m/1 ascii:x tr(y)"):
            self.assertFalse(manager.can_process(BytesIO(data)))

    def test_wallet_name_with_a_space(self):
        cmd, stream = self.get_manager().parse_stream(
            BytesIO(b"My wallet&wsh(sortedmulti(2,[b317ec86/48h"))
        self.assertEqual(cmd, ADD_WALLET)
        self.assertEqual(stream.tell(), 0)
