import gc
import os
import unittest

import platform


# Regression test for a 2026-11 finding (SOURCE 01d3f1147): load_wallets()
# must isolate a corrupt wallet folder instead of returning [] and
# orphaning every surviving wallet (apps/wallets/manager.py).
#
# The companion SOURCE test TestBackupMnemonicReinit (backup.py must route
# mnemonic restore through the root set_mnemonic flow so init_apps() re-runs)
# is NOT ported: backup.process_host_command builds Prompt/MnemonicTable
# lvgl screens, which block headless in the unix harness (verified: an
# import-and-instantiate probe hangs). Verify that fix on-device instead:
# restore a mnemonic via the backup app, then confirm the wallets moved to
# the new key's fingerprint dir.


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

    def test_other_errors_keep_the_wallet(self):
        """Only a corrupt wallet is deleted, not one that can't be read now"""
        ks, mgr = self._setup_two_wallets()
        cls = mgr.WalletClass
        original = cls.from_path
        for error in (OSError(5), ValueError("unknown descriptor")):

            def from_path(path, keystore):
                if path.endswith("/1"):
                    raise error
                return original(path, keystore)

            cls.from_path = from_path
            try:
                self.assertEqual(len(mgr.load_wallets()), 1)
            finally:
                cls.from_path = original
            self.assertEqual(len(mgr.load_wallets()), 2)

    def test_nothing_loads(self):
        """The new default wallet does not replace one that did not load"""
        ks, mgr = self._setup_two_wallets()
        cls = mgr.WalletClass
        original = cls.from_path
        with open(mgr.path + "/0/descriptor", "rb") as f:
            stored = f.read()

        def from_path(path, keystore):
            raise OSError(5)

        cls.from_path = from_path
        try:
            mgr.init(ks, "main", lambda title=None: None, None)
        finally:
            cls.from_path = original
        self.assertEqual(len(mgr.wallets), 1)
        self.assertEqual(mgr.wallets[0].path, mgr.path + "/2")
        with open(mgr.path + "/0/descriptor", "rb") as f:
            self.assertEqual(f.read(), stored)
