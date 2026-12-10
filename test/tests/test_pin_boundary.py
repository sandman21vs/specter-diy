import os
import platform
from unittest import TestCase

from keystore import FlashKeyStore
from keystore.core import PinError

# Subdirectory of the shared testdir (cleared once at suite start by
# run_tests.py via util.clear_testdir); isolated from the specter-diy
# reference keystore tests that use testdir/ directly.
TEST_DIR = "testdir/pin_boundary"
PIN = "1234"
WRONG_PIN = "9999"


def mkdirs(path):
    """Create path and every parent directory. platform.maybe_mkdir here is
    single-level (os.mkdir with swallowed failures), so nested test
    directories must be created parent-first."""
    parts = path.split("/")
    for i in range(1, len(parts) + 1):
        platform.maybe_mkdir("/".join(parts[:i]))


def init_keystore(ks):
    mkdirs(ks.path)
    ks.load_secret(ks.path)
    ks.load_state()
    ks.initialized = True


class TestPinBoundary(TestCase):
    """FlashKeyStore._unlock PIN attempt-count boundary (10 chances)."""

    def get_keystore(self):
        """Clean up the test folder and create a fresh keystore with a PIN set"""
        try:
            platform.delete_recursively(TEST_DIR)
            os.rmdir(TEST_DIR)
        except:
            pass
        ks = FlashKeyStore()
        ks.path = TEST_DIR
        init_keystore(ks)
        ks._set_pin(PIN)
        return ks

    def test_correct_pin_on_tenth_attempt_unlocks(self):
        """9 wrong attempts, then the correct PIN on attempt 10 must unlock"""
        ks = self.get_keystore()
        ks.lock()
        for _ in range(9):
            with self.assertRaises(PinError):
                ks._unlock(WRONG_PIN)
        self.assertEqual(ks.pin_attempts_left, 1)
        self.assertTrue(ks.is_locked)
        ks._unlock(PIN)
        self.assertFalse(ks.is_locked)
        self.assertEqual(ks.pin_attempts_left, ks.pin_attempts_max)

    def test_tenth_wrong_attempt_wipes(self):
        """The 10th wrong attempt wipes the keystore"""
        ks = self.get_keystore()
        ks.lock()
        for _ in range(9):
            with self.assertRaises(PinError):
                ks._unlock(WRONG_PIN)
        with self.assertRaises(platform.CriticalErrorWipeImmediately):
            ks._unlock(WRONG_PIN)
        # keystore files are deleted
        self.assertFalse(platform.file_exists(TEST_DIR + "/secret"))
        self.assertFalse(platform.file_exists(TEST_DIR + "/pin"))
        self.assertFalse(platform.file_exists(TEST_DIR + "/enc_secret"))

    def test_attempts_left_survive_reload(self):
        """Wrong attempts persist: a re-instantiated keystore continues the count"""
        ks = self.get_keystore()
        ks.lock()
        for _ in range(3):
            with self.assertRaises(PinError):
                ks._unlock(WRONG_PIN)
        # reload from the same path (fresh instance, as after a reboot)
        ks2 = FlashKeyStore()
        ks2.path = TEST_DIR
        init_keystore(ks2)
        self.assertEqual(ks2.pin_attempts_left, 7)
        # counter continues: 6 more wrong attempts leave exactly one
        for _ in range(6):
            with self.assertRaises(PinError):
                ks2._unlock(WRONG_PIN)
        self.assertEqual(ks2.pin_attempts_left, 1)
        # the 10th wrong attempt overall wipes
        with self.assertRaises(platform.CriticalErrorWipeImmediately):
            ks2._unlock(WRONG_PIN)

    def test_correct_pin_resets_attempts(self):
        """A correct PIN restores a fresh full budget of attempts"""
        ks = self.get_keystore()
        ks.lock()
        for _ in range(9):
            with self.assertRaises(PinError):
                ks._unlock(WRONG_PIN)
        self.assertEqual(ks.pin_attempts_left, 1)
        ks._unlock(PIN)
        self.assertEqual(ks.pin_attempts_left, ks.pin_attempts_max)
        # a fresh budget: 9 more wrong attempts survive...
        ks.lock()
        for _ in range(9):
            with self.assertRaises(PinError):
                ks._unlock(WRONG_PIN)
        self.assertEqual(ks.pin_attempts_left, 1)
        # ...and the correct PIN still unlocks on the tenth of the new budget
        ks._unlock(PIN)
        self.assertFalse(ks.is_locked)