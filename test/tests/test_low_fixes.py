import gc
import os
import unittest
from io import BytesIO

import platform


# Regression tests for the bucket-A robustness findings of the 2026-11
# review (SOURCE 0c36e8e1c): friendly errors on host-facing paths and
# bounded USB staging.
#
# Not ported from SOURCE's test_low_fixes.py:
# - TestMnemonicImportStripping: maybe_import_mnemonic()/import_mnemonic()
#   build MnemonicPrompt lvgl screens, which block headless in the unix
#   harness, and the SOURCE teardown deletes screens via display.del_async /
#   display.update (Tab5-only). Verify the stripping on-device.
# - TestScanStartFailure / TestBcur2ForgedHeader: the Tab5 camera stack
#   (hosts/qr_transport.py) does not exist in this port.


def _cleanup(path):
    try:
        platform.delete_recursively(path)
        os.rmdir(path)
    except:
        pass


def _mkdirs(path):
    """platform.maybe_mkdir is single-level here (failures swallowed), so
    nested test directories must be created parent-first."""
    parts = path.split("/")
    for i in range(1, len(parts) + 1):
        platform.maybe_mkdir("/".join(parts[:i]))


def _mnemonic():
    from embit import bip39

    return bip39.mnemonic_from_bytes(b"\x01" * 16)


class TestLabelErrorPropagation(unittest.TestCase):
    """set_label() must propagate a save failure instead of reporting success."""

    DIR = "testdir/label_err"

    def setUp(self):
        gc.collect()
        _cleanup(self.DIR)
        _mkdirs(self.DIR)

    def tearDown(self):
        _cleanup(self.DIR)
        gc.collect()

    def test_set_label_success(self):
        from apps.label import App

        app = App(self.DIR)
        app.set_label("Test")
        with open(self.DIR + "/label") as f:
            self.assertEqual(f.read(), "Test")

    def test_set_label_failure_raises(self):
        # a write failure (e.g. a QSPI error) must surface as AppError so the
        # host command reports the failure, not success
        from app import AppError
        from apps.label import App

        app = App(self.DIR)
        # make the write fail: the label path is a directory
        os.mkdir(self.DIR + "/label")
        self.assertRaises(AppError, app.set_label, "Test")


class TestXpubsSaveSdNoCard(unittest.TestCase):
    """'Save to SD' without a card must raise a friendly AppError, not a raw
    OSError from opening a file on an unmounted /sd."""

    DIR = "testdir/xpubs_nocard"

    def setUp(self):
        gc.collect()
        _cleanup(self.DIR)

    def tearDown(self):
        _cleanup(self.DIR)
        gc.collect()

    def test_save_to_sd_no_card_raises_apperror(self):
        import asyncio

        from app import AppError
        import apps.xpubs.xpubs as xpubs_mod
        from apps.xpubs.xpubs import XpubApp
        from keystore import FlashKeyStore
        from platform import SDCard

        ks = FlashKeyStore()
        ks.path = self.DIR + "/keystore"
        _mkdirs(ks.path)
        ks.load_secret(ks.path)
        ks.load_state()
        ks.initialized = True
        ks.show_loader = lambda title=None: None
        ks.set_mnemonic(_mnemonic())

        app = XpubApp(self.DIR + "/xpubs")
        app.init(ks, "main", lambda title=None: None, None)

        # XPubScreen builds lvgl QR widgets, which block headless in the unix
        # harness (verified: construction hangs) — stub the screen name in the
        # app module so show_xpub's real flow runs up to the SD guard.
        class FakeXPubScreen:
            CREATE_WALLET = 0x01

            def __init__(self, xpub=None, slip132=None, prefix=None, **kwargs):
                pass

        real_screen = xpubs_mod.XPubScreen
        xpubs_mod.XPubScreen = FakeXPubScreen

        class NoCardSD(SDCard):
            # TARGET's is_present is a property (SOURCE's is a method)
            @property
            def is_present(self):
                return False

        orig = platform.sdcard
        platform.sdcard = NoCardSD(None)
        try:
            async def show_fn(scr):
                # any truthy value other than CREATE_WALLET takes the
                # "save to SD" branch (the screen's save button returns the
                # xpub text)
                return "dummy-xpub-text"

            with self.assertRaises(AppError):
                asyncio.run(app.show_xpub("m/84h/0h/0h", show_fn))
        finally:
            platform.sdcard = orig
            xpubs_mod.XPubScreen = real_screen


class TestMissingUtxoFriendlyError(unittest.TestCase):
    """A PSBT input without witness_utxo/non_witness_utxo must raise a
    friendly AppError in preprocess_psbt, not a raw AttributeError."""

    DIR = "testdir/missing_utxo"
    # regtest wpkh PSBT: the specter-diy reference fixture (test_sign.py)
    UNSIGNED = "cHNidP8BAHECAAAAAWzGfenb3RfMnjMnbG3ma7oQc2hXxtwJfVVmgrnWm+4UAQAAAAD9////AtYbLAQAAAAAFgAUrNujDLwLZgayRWvplXj9l9JCeCWAlpgAAAAAABYAFCwSoUTerJLG437IpfbWF8DgWx6kAAAAAAABAHECAAAAAYWnVTba+0vAveezgcq1RYQ/kgJWaR18whFlaiyB21+IAQAAAAD9////AoCWmAAAAAAAFgAULBKhRN6sksbjfsil9tYXwOBbHqTkssQEAAAAABYAFB8nluuilYNXa/NkD0Yl26S/P0uNAAAAAAEBH+SyxAQAAAAAFgAUHyeW66KVg1dr82QPRiXbpL8/S40iBgIaiZEUrL8SsjMa8kjotFVJqjhEQ9YTjOUqkhEyemGmNhj7fB8RVAAAgAEAAIAAAACAAQAAAAIAAAAAIgID2bmiDcc2vHCuHg7T/C0YXLPanHBaS665367wqdHd9AgY+3wfEVQAAIABAACAAAAAgAEAAAAEAAAAAAA="

    def setUp(self):
        gc.collect()
        _cleanup(self.DIR)

    def tearDown(self):
        _cleanup(self.DIR)
        gc.collect()

    def test_missing_utxo_raises_apperror(self):
        from app import AppError
        from apps.wallets.manager import WalletManager
        from embit.psbt import PSBT
        from keystore import FlashKeyStore

        psbt = PSBT.from_string(self.UNSIGNED)
        # strip the UTXO: the input is then un-signable, and
        # verify(ignore_missing=True) allows it through to the metadata pass
        psbt.inputs[0].witness_utxo = None
        psbt.inputs[0].non_witness_utxo = None
        s = BytesIO(psbt.serialize())

        ks = FlashKeyStore()
        ks.path = self.DIR + "/keystore"
        _mkdirs(ks.path)
        ks.load_secret(ks.path)
        ks.load_state()
        ks.initialized = True
        ks.show_loader = lambda title=None: None
        ks.set_mnemonic("ability " * 11 + "acid")

        mgr = WalletManager(self.DIR + "/wallets")
        mgr.init(ks, "regtest", lambda title=None: None, None)

        fout = BytesIO()
        try:
            mgr.preprocess_psbt(s, fout)
            # (the vendored TestCase has no .fail())
            self.assertTrue(False, "preprocess_psbt accepted an input without UTXO")
        except AppError as e:
            self.assertIn("UTXO", str(e))


class TestUsbPendingCap(unittest.TestCase):
    """USBHost.read_to_file must cap EOL-less staging data so a hostile host
    cannot fill the ~10 MB vfs partition."""

    DIR = "testdir/usb_cap"

    class FakeUSB:
        def __init__(self, chunks):
            self.chunks = list(chunks)

        def read(self, n=64):
            if self.chunks:
                return self.chunks.pop(0)
            return b""

    def setUp(self):
        gc.collect()
        _cleanup(self.DIR)
        _mkdirs(self.DIR)

    def tearDown(self):
        _cleanup(self.DIR)
        gc.collect()

    def test_pending_data_capped(self):
        from hosts.core import HostError
        from hosts.usb import USBHost

        host = USBHost(self.DIR)
        host.MAX_PENDING_SIZE = 200
        host.usb = self.FakeUSB([b"a" * 64] * 10)
        # three 64-byte chunks (192 B) stage fine; the fourth would exceed
        # the cap and must raise instead of growing the file
        self.assertIsNone(host.read_to_file())
        self.assertIsNone(host.read_to_file())
        self.assertIsNone(host.read_to_file())
        with self.assertRaises(HostError):
            host.read_to_file()
        # the pending data was cleaned up; nothing left on the partition
        self.assertIsNone(host.f)
        self.assertEqual(host._data_len, 0)

    def test_complete_command_within_cap_ok(self):
        from hosts.usb import USBHost

        host = USBHost(self.DIR)
        host.MAX_PENDING_SIZE = 200
        host.usb = self.FakeUSB([b"getlabel", b"\n"])
        self.assertIsNone(host.read_to_file())  # no EOL yet: still staging
        res = host.read_to_file()
        self.assertEqual(res, self.DIR + "/data")
        self.assertEqual(host._data_len, 0)