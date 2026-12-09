import os
import hmac
import platform

from unittest import TestCase

from keystore import FlashKeyStore
from helpers import derive_pin_secret, legacy_pin_secret, tagged_hash
from rng import get_random_bytes

# Subdirectory of the shared testdir (cleared once at suite start by
# run_tests.py via util.clear_testdir); isolated from the other keystore tests.
NEW_DIR = "testdir/keystore_hardening/new"
LEGACY_DIR = "testdir/keystore_hardening/legacy"
PIN = "123456"


def mkdirs(path):
    """Create path and every parent directory. platform.maybe_mkdir here is
    single-level (os.mkdir with swallowed failures), so nested test
    directories must be created parent-first."""
    parts = path.split("/")
    for i in range(1, len(parts) + 1):
        platform.maybe_mkdir("/".join(parts[:i]))


def init_keystore(ks):
    """Load secret + PIN state from disk (as FlashKeyStore.init does, minus the
    async parent init)."""
    mkdirs(ks.path)
    ks.load_secret(ks.path)
    ks.load_state()
    ks.initialized = True


def cleanup(path):
    try:
        platform.delete_recursively(path)
        os.rmdir(path)
    except:
        pass


class TestPinDerivation(TestCase):
    """pin_secret uses the stretched PBKDF2 key; legacy keystores keep unlocking."""

    def get_keystore(self):
        """A fresh keystore with a PIN set through the normal _set_pin path."""
        cleanup(NEW_DIR)
        ks = FlashKeyStore()
        ks.path = NEW_DIR
        init_keystore(ks)
        ks._set_pin(PIN)
        return ks

    def test_new_keystore_uses_stretched_derivation(self):
        """The derived pin_secret is the stretched key, not the legacy one, and
        unlocking with it works."""
        ks = self.get_keystore()
        self.assertEqual(ks.pin_secret, derive_pin_secret(ks.secret, PIN))
        self.assertNotEqual(ks.pin_secret, legacy_pin_secret(ks.secret, PIN))
        ks.lock()
        ks._unlock(PIN)
        self.assertFalse(ks.is_locked)
        self.assertIsNotNone(ks.enc_secret)

    def test_new_keystore_enc_secret_under_stretched_key(self):
        """A newly written enc_secret file decrypts under the stretched key and
        NOT under the legacy key (the AEAD MAC is the discriminator)."""
        ks = self.get_keystore()
        fpath = ks.path + "/enc_secret"
        _, secret = ks.load_aead(fpath, derive_pin_secret(ks.secret, PIN))
        self.assertEqual(secret, ks.enc_secret)
        with self.assertRaises(Exception):
            ks.load_aead(fpath, legacy_pin_secret(ks.secret, PIN))

    def _build_legacy_keystore(self, pin):
        """Build a keystore whose enc_secret is encrypted under the LEGACY
        single-SHA256 key, as a pre-stretching custodial device would have
        written it. Returns (fresh_locked_instance, enc_secret_plaintext)."""
        cleanup(LEGACY_DIR)
        ks = FlashKeyStore()
        ks.path = LEGACY_DIR
        init_keystore(ks)  # creates secret + empty pin file
        # verification HMAC: byte-identical to the legacy format
        ks.pin = hmac.new(
            key=tagged_hash("pin", ks.secret), msg=pin.encode(), digestmod="sha256"
        ).digest()
        ks._pin_attempts_max = 10
        ks._pin_attempts_left = 10
        ks.save_state()
        # enc_secret encrypted under the LEGACY key (not the stretched one)
        enc_secret = get_random_bytes(32)
        ks.save_aead(
            ks.path + "/enc_secret",
            plaintext=enc_secret,
            key=legacy_pin_secret(ks.secret, pin),
        )
        # fresh instance (as after a reboot) so _unlock takes the stretched
        # path and must fall back to the legacy key via the AEAD MAC check
        ks2 = FlashKeyStore()
        ks2.path = LEGACY_DIR
        init_keystore(ks2)
        return ks2, enc_secret

    def test_legacy_keystore_still_unlocks(self):
        """A legacy-format keystore (enc_secret under the single-SHA256 key)
        still unlocks: the stretched key is tried first, the AEAD MAC check
        fails, and the legacy-key fallback recovers enc_secret."""
        ks, enc_secret = self._build_legacy_keystore(PIN)
        # the two keys genuinely differ, so the stretched load must fail
        self.assertNotEqual(
            derive_pin_secret(ks.secret, PIN), legacy_pin_secret(ks.secret, PIN)
        )
        ks._unlock(PIN)
        self.assertFalse(ks.is_locked)
        # the fallback recovered the legacy-encrypted enc_secret
        self.assertEqual(ks.enc_secret, enc_secret)


class TestPinMinLength(TestCase):
    """PinScreen enforces a minimum length when setting a PIN, but still allows
    unlocking with an existing (possibly shorter) PIN.

    Ported from SOURCE (tab5-esp tab5/tests/test_keystore_hardening.py:113-183).
    The deferral this replaces ("no GUI-capable runner") is retired by commit
    4af835e: run_tests.py initializes the display before importing the tests
    package, so PinScreen constructs headless at 480x800. Adaptations: the
    display is already initialized by the runner; screens load with
    lv.screen_load and tear down with obj.delete_async() (this binding has no
    display.del_async); the vendored TestCase has no assertGreaterEqual, so the
    MIN_PIN_LENGTH floor uses assertTrue with a comparison.
    """

    def setUp(self):
        import gc

        gc.collect()
        from gui.common import init_styles
        from gui.components import styles

        # Re-initializing while earlier tests' LVGL objects are alive dangles
        # their raw style pointers; skip when styles already exist.
        if "theme" not in styles:
            init_styles()
        self._screens = []

    def tearDown(self):
        import gc

        import display
        import lvgl as lv

        # Mirror gui/core.load_screen: load the replacement before deleting the
        # active screen, or LVGL leaves the active-screen pointer dangling.
        lv.screen_load(lv.obj())
        for scr in self._screens:
            scr.delete_async()
        self._screens = []
        gc.collect()
        for _ in range(2):
            display.update(30)

    def show(self, scr):
        import display
        import lvgl as lv

        self._screens.append(scr)
        lv.screen_load(scr)
        for _ in range(2):
            display.update(30)
        return scr

    def test_too_short_pin_rejected(self):
        from gui.screens import PinScreen
        from keystore.ram import MIN_PIN_LENGTH

        self.assertTrue(MIN_PIN_LENGTH >= 4)
        scr = self.show(PinScreen(min_length=MIN_PIN_LENGTH))
        scr.pin.set_text("123")  # shorter than MIN_PIN_LENGTH
        scr.submit()
        self.assertTrue(scr.waiting)  # not released to the caller
        self.assertIn("at least", scr.warning.get_text())

    def test_empty_pin_rejected(self):
        from gui.screens import PinScreen
        from keystore.ram import MIN_PIN_LENGTH

        scr = self.show(PinScreen(min_length=MIN_PIN_LENGTH))
        scr.submit()  # empty input
        self.assertTrue(scr.waiting)

    def test_pin_at_minimum_accepted(self):
        from gui.screens import PinScreen
        from keystore.ram import MIN_PIN_LENGTH

        scr = self.show(PinScreen(min_length=MIN_PIN_LENGTH))
        scr.pin.set_text("1" * MIN_PIN_LENGTH)  # exactly the minimum
        scr.submit()
        self.assertFalse(scr.waiting)  # released

    def test_unlock_mode_allows_short_pin(self):
        """get_pin leaves min_length at 0, so an existing short PIN still unlocks."""
        from gui.screens import PinScreen

        scr = self.show(PinScreen())  # default min_length=0
        scr.pin.set_text("123")
        scr.submit()
        self.assertFalse(scr.waiting)


class TestWipeFailure(TestCase):
    """platform.wipe() reports a failed delete instead of swallowing it, and
    still reboots (the tamper path is unchanged)."""

    def setUp(self):
        self._orig_delete = platform.delete_recursively
        self._orig_reboot = platform.reboot
        self.rebooted = False

    def tearDown(self):
        platform.delete_recursively = self._orig_delete
        platform.reboot = self._orig_reboot

    def _raising_delete(self, path, include_self=False):
        raise RuntimeError("simulated delete failure")

    def _recording_reboot(self):
        self.rebooted = True

    def test_wipe_reports_delete_failure_and_still_reboots(self):
        platform.delete_recursively = self._raising_delete
        platform.reboot = self._recording_reboot
        failed = platform.wipe()
        # both paths are attempted independently and each failure is reported
        self.assertEqual(len(failed), 2)
        for _path, err in failed:
            self.assertIn("simulated delete failure", err)
        # the tamper path still reboots regardless of the failure
        self.assertTrue(self.rebooted)

    def test_wipe_reports_no_failure_when_delete_succeeds(self):
        platform.delete_recursively = lambda path, include_self=False: True
        platform.reboot = self._recording_reboot
        failed = platform.wipe()
        self.assertEqual(failed, [])
        self.assertTrue(self.rebooted)