import gc
import os
import unittest
from io import BytesIO

import platform


# Regression test for a 2026-11 finding (SOURCE 01d3f1147): load_wallets()
# must isolate a corrupt wallet folder instead of returning [] and
# orphaning every surviving wallet (apps/wallets/manager.py).
#
# The companion SOURCE test TestBackupMnemonicReinit (backup.py must route
# mnemonic restore through the root set_mnemonic flow so init_apps() re-runs)
# WAS deferred here ("backup.process_host_command builds Prompt/MnemonicTable
# lvgl screens, which block headless"). Commit 4af835e made the runner
# GUI-capable, so it is now ported -- see the class at the bottom of this
# file. SOURCE's teardown (display.del_async, Tab5-only) is adapted to this
# binding's obj.delete_async(); the screen-building fix is verified here
# (apps/backup.py:33-41 routes through communicate(b"set_mnemonic ...")).


def _cleanup(path):
    try:
        platform.delete_recursively(path)
        os.rmdir(path)
    except:
        pass


def _mkdirs(path):
    """TARGET's platform.maybe_mkdir is single-level with swallowed failures
    (SOURCE's is recursive), so nested test directories must be created
    parent-first — same as test_pin_boundary.mkdirs."""
    parts = path.split("/")
    for i in range(1, len(parts) + 1):
        platform.maybe_mkdir("/".join(parts[:i]))


def _mnemonic():
    from embit import bip39

    return bip39.mnemonic_from_bytes(b"\x01" * 16)


class TestLoadWalletsIsolation(unittest.TestCase):
    """One corrupt wallet folder must not make ALL wallets vanish."""

    DIR = "testdir/wallet_load_isolation"

    def setUp(self):
        gc.collect()
        _cleanup(self.DIR)

    def tearDown(self):
        _cleanup(self.DIR)
        gc.collect()

    def _setup_two_wallets(self):
        from embit.networks import NETWORKS
        from keystore import FlashKeyStore
        from apps.wallets.manager import WalletManager

        ks = FlashKeyStore()
        ks.path = self.DIR + "/keystore"
        _mkdirs(ks.path)
        ks.load_secret(ks.path)
        ks.load_state()
        ks.initialized = True
        ks.show_loader = lambda title=None: None
        ks.set_mnemonic(_mnemonic())
        mgr = WalletManager(self.DIR + "/wallets")
        # as Specter.init_apps: (keystore, network, show_loader, communicate)
        mgr.init(ks, "main", lambda title=None: None, None)
        # second wallet on a different account of the same key
        xpub = ks.get_xpub("m/84h/0h/1h").to_base58(NETWORKS["main"]["xpub"])
        w = mgr.parse_wallet("Second&wpkh(%s)" % xpub)
        mgr.add_wallet(w)
        self.assertEqual(len(mgr.wallets), 2)
        return ks, mgr

    def test_all_wallets_load_when_healthy(self):
        ks, mgr = self._setup_two_wallets()
        wallets = mgr.load_wallets()
        self.assertEqual(len(wallets), 2)

    def test_corrupt_wallet_folder_is_skipped(self):
        ks, mgr = self._setup_two_wallets()
        # corrupt folder 0's descriptor: the AEAD MAC check will fail
        with open(mgr.path + "/0/descriptor", "wb") as f:
            f.write(b"corrupted data")
        # capture the skip message
        import builtins

        real_print = builtins.print
        log = []
        builtins.print = lambda *a: log.append(" ".join(str(x) for x in a))
        try:
            wallets = mgr.load_wallets()
        finally:
            builtins.print = real_print
        # the healthy wallet (folder 1) survives
        self.assertEqual(len(wallets), 1)
        self.assertEqual(wallets[0].path, mgr.path + "/1")
        # the corrupt folder was removed and reported
        self.assertFalse(platform.file_exists(mgr.path + "/0"))
        self.assertTrue(any("wallet 0" in m for m in log))


class TestBackupMnemonicReinit(unittest.TestCase):
    """A confirmed backup restore must re-initialize the apps (init_apps),
    so wallets move to the new key's fingerprint dir.

    Ported from SOURCE (tab5-esp tab5/tests/test_wallet_backup_fixes.py:104-207).
    The deferral this replaces ("Prompt/MnemonicTable block headless") is
    retired by commit 4af835e (GUI-capable runner). TARGET's fix is present:
    apps/backup.py:33-41 routes the restore through
    communicate(b"set_mnemonic ...") -> the root flow -> Specter.set_mnemonic
    -> init_apps(). Adaptations: the display is initialized by the runner
    (init_styles guarded in setUp); screens tear down with obj.delete_async()
    (this binding has no display.del_async); TARGET's maybe_mkdir is
    single-level, so DIR is created parent-first (_mkdirs) before BackupApp(DIR);
    SOURCE's _make_specter wiring (FakeGui/FakeKeystore/RecordingApp +
    specter.init_apps()) is ported minimally so communicate() resolves.
    """

    DIR = "testdir/backup_mnemonic_reinit"

    def setUp(self):
        gc.collect()
        from gui.common import init_styles
        from gui.components import styles

        if "theme" not in styles:
            init_styles()
        _cleanup(self.DIR)
        # BackupApp(DIR) -> BaseApp.__init__ -> maybe_mkdir, which is
        # single-level here: create the parents first.
        _mkdirs(self.DIR)
        self._screens = []

    def tearDown(self):
        # the restore screen is never loaded by the fake show_fn; delete it
        # like gui/core.load_screen would (load a replacement first).
        import display
        import lvgl as lv

        lv.screen_load(lv.obj())
        for scr in self._screens:
            scr.delete_async()
        self._screens = []
        _cleanup(self.DIR)
        gc.collect()
        for _ in range(2):
            display.update(30)

    def _make_show_fn(self, result):
        # process_host_command calls `await show_fn(scr)`; record the screen
        # so tearDown can delete it.
        async def show_fn(scr):
            self._screens.append(scr)
            return result

        return show_fn

    class FakeKeystore:
        def __init__(self):
            self.mnemonics = []

        def set_mnemonic(self, mnemonic, password=""):
            self.mnemonics.append(mnemonic)

    class RecordingApp:
        def __init__(self):
            self.inited = []

        def init(self, keystore, network, show_loader, communicate):
            self.inited.append((keystore, network))

    def _make_specter(self, ks, rec):
        from specter import Specter
        from apps.backup import App as BackupApp

        class FakeGui:
            background = None
            show_loader = lambda title=None: None

            async def prompt(self, title, message):
                return True

        backup = BackupApp(self.DIR)
        specter = Specter(
            gui=FakeGui(),
            keystores=[],
            hosts=[],
            apps=[backup, rec],
            settings_path=self.DIR + "/specter",
        )
        specter.keystore = ks
        # the initial app init, as at boot
        specter.init_apps()
        return backup

    def test_confirmed_restore_reinits_apps(self):
        import asyncio

        mnemonic = _mnemonic()
        ks = self.FakeKeystore()
        rec = self.RecordingApp()
        backup = self._make_specter(ks, rec)
        self.assertEqual(len(rec.inited), 1)

        stream = BytesIO(b"bip39: " + mnemonic.encode())
        res = asyncio.run(backup.process_host_command(stream, self._make_show_fn(True)))
        self.assertTrue(res)
        # the mnemonic went through the keystore (via the root flow)...
        self.assertEqual(ks.mnemonics, [mnemonic])
        # ...and the apps were re-initialized afterwards (init_apps)
        self.assertEqual(len(rec.inited), 2)
        self.assertIs(rec.inited[1][0], ks)

    def test_cancelled_restore_does_nothing(self):
        import asyncio

        ks = self.FakeKeystore()
        rec = self.RecordingApp()
        backup = self._make_specter(ks, rec)

        stream = BytesIO(b"bip39: " + _mnemonic().encode())
        res = asyncio.run(backup.process_host_command(stream, self._make_show_fn(False)))
        self.assertFalse(res)
        self.assertEqual(ks.mnemonics, [])
        self.assertEqual(len(rec.inited), 1)