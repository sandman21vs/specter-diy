"""A recovery phrase scanned or opened as "bip39: ..." has to load like any
other: the apps must move to the folder of the new key"""
import asyncio
from io import BytesIO
from unittest import TestCase

import apps.backup as backup
from specter import Specter
from .util import clear_testdir, get_keystore, get_wallets_app

OLD = "abandon " * 11 + "about"
NEW = "ability " * 11 + "acid"


class FakePrompt:
    message = None

    def __init__(self, *args, **kwargs):
        pass


class FakeTable:
    shown = None

    def __init__(self, scr):
        pass

    def align_to(self, *args):
        pass

    def set_mnemonic(self, mnemonic):
        FakeTable.shown = mnemonic


class FakeGUI:
    def show_loader(self, *args, **kwargs):
        pass

    async def prompt(self, *args, **kwargs):
        return True


class BackupAppTest(TestCase):
    def setUp(self):
        clear_testdir()
        self.screens = backup.Prompt, backup.MnemonicTable
        backup.Prompt, backup.MnemonicTable = FakePrompt, FakeTable
        FakeTable.shown = None
        self.keystore = get_keystore(mnemonic=OLD, password="")
        self.wallets = get_wallets_app(self.keystore, "test")
        self.app = backup.App("testdir/backup")
        self.specter = Specter(gui=FakeGUI(), keystores=[], hosts=[],
                               apps=[self.wallets, self.app],
                               settings_path="testdir/hosts", network="test")
        self.specter.keystore = self.keystore
        self.specter.init_apps()

    def tearDown(self):
        backup.Prompt, backup.MnemonicTable = self.screens
        clear_testdir()

    def scan(self, data, answer):
        async def show(scr):
            return answer

        return asyncio.run(self.app.process_host_command(BytesIO(data), show))

    def test_apps_move_to_the_new_key(self):
        old = self.wallets.manager.path
        self.assertTrue(self.scan(b"bip39: " + NEW.encode(), True))
        self.assertEqual(FakeTable.shown, NEW)
        self.assertEqual(self.keystore.mnemonic, NEW)
        expected = get_keystore(mnemonic=NEW, password="").fingerprint
        self.assertEqual(self.keystore.fingerprint, expected)
        self.assertNotEqual(self.wallets.manager.path, old)

    def test_refused_phrase_changes_nothing(self):
        old, fingerprint = self.wallets.manager.path, self.keystore.fingerprint
        self.assertFalse(self.scan(b"bip39: " + NEW.encode(), False))
        self.assertEqual(self.keystore.mnemonic, OLD)
        self.assertEqual(self.keystore.fingerprint, fingerprint)
        self.assertEqual(self.wallets.manager.path, old)

    def test_invalid_phrase_is_refused(self):
        with self.assertRaises(backup.AppError):
            self.scan(b"bip39: " + b"abandon " * 12, True)
        self.assertEqual(self.keystore.mnemonic, OLD)
