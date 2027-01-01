from unittest import TestCase
from keystore import FlashKeyStore, PinError
import os
import platform
import keystore.flash as flash
import asyncio

TEST_DIR = "testdir"

def init_keystore(ks):
    platform.maybe_mkdir(ks.path)
    ks.load_secret(ks.path)
    ks.load_state()
    ks.initialized = True

class FlashKeyStoreTest(TestCase):

    def get_keystore(self):
        """Clean up the test folder and create fresh keystore"""
        try:
            platform.delete_recursively(TEST_DIR)
            os.rmdir(TEST_DIR)
        except:
            pass
        FlashKeyStore.path = TEST_DIR
        return FlashKeyStore()

    def get_open_keystore(self):
        """Keystore with a PIN and a key loaded"""

        async def name(*args, **kwargs):
            return "test"

        ks = self.get_keystore()
        ks.show_loader = lambda *args, **kwargs: None
        ks.get_input = name
        init_keystore(ks)
        ks._set_pin("1234")
        ks.set_mnemonic("ability " * 11 + "acid", "")
        return ks

    def test_saving_keeps_the_passphrase(self):
        """A key saved with a passphrase in use stays loaded with it"""
        ks = self.get_open_keystore()
        plain = ks.fingerprint
        ks.set_mnemonic(password="secret")
        loaded = ks.fingerprint
        self.assertNotEqual(plain, loaded)
        asyncio.run(ks.save_mnemonic())
        self.assertEqual(ks.fingerprint, loaded)
        # the file has the phrase without the passphrase, as the device says
        asyncio.run(ks.load_mnemonic(ks.path + "/reckless.test"))
        self.assertEqual(ks.fingerprint, plain)

    def test_failed_delete_is_reported(self):
        """Never says "deleted" for a key that is still there"""
        ks = self.get_open_keystore()
        asyncio.run(ks.save_mnemonic())
        file = ks.path + "/reckless.test"

        async def select():
            return file

        class BrokenOS:
            def remove(self, name):
                raise OSError(5)

        ks.select_file = select
        original = flash.os
        flash.os = BrokenOS()
        try:
            with self.assertRaises(flash.KeyStoreError):
                asyncio.run(ks.delete_mnemonic())
        finally:
            flash.os = original
        self.assertTrue(platform.file_exists(file))
        self.assertTrue(asyncio.run(ks.delete_mnemonic()))
        self.assertFalse(platform.file_exists(file))

    def interrupted_pin_change(self, method):
        """Changes the PIN 1234 to 5678 and loses power in ks.<method>"""
        ks = self.get_open_keystore()
        asyncio.run(ks.save_mnemonic())

        def power_cut(*args):
            raise RuntimeError("power cut")

        if method == "rename":

            class BrokenOS:
                rename = power_cut

            original = flash.os
            flash.os = BrokenOS()
        else:
            setattr(ks, method, power_cut)
        try:
            with self.assertRaises(RuntimeError):
                ks._set_pin("5678")
        finally:
            if method == "rename":
                flash.os = original
        ks = FlashKeyStore()
        ks.show_loader = lambda *args, **kwargs: None
        init_keystore(ks)
        return ks

    def check_opens(self, ks, pin, wrong):
        with self.assertRaises(PinError):
            ks._unlock(wrong)
        for _ in range(2):
            ks._unlock(pin)
            asyncio.run(ks.load_mnemonic(ks.path + "/reckless.test"))
            self.assertEqual(ks.mnemonic, "ability " * 11 + "acid")
            self.assertFalse(platform.file_exists(ks.path + "/enc_secret.new"))

    def test_pin_change_interrupted_before_the_pin(self):
        self.check_opens(self.interrupted_pin_change("save_state"), "1234", "5678")

    def test_pin_change_interrupted_after_the_pin(self):
        self.check_opens(self.interrupted_pin_change("rename"), "5678", "1234")

    def test_create_config(self):
        """Test initial config creation"""
        ks = self.get_keystore()
        init_keystore(ks)
        files = [f[0] for f in os.ilistdir(TEST_DIR)]
        self.assertTrue("secret" in files)
        self.assertTrue("pin" in files)
        self.assertEqual(ks.is_pin_set, False)
        self.assertEqual(ks.pin_attempts_left, ks.pin_attempts_max)
        self.assertTrue(ks.pin_attempts_left is not None)

    def test_change_secret(self):
        """Test wipe exception if secret is changed"""
        # create keystore
        ks = self.get_keystore()
        init_keystore(ks)
        files = [f[0] for f in os.ilistdir(TEST_DIR)]
        self.assertTrue("secret" in files)
        self.assertTrue("pin" in files)
        # now change secret value
        with open(TEST_DIR+"/secret", "wb") as f:
            # a different value
            f.write(b"5"*32)
        ks = FlashKeyStore()
        # check it raises
        with self.assertRaises(platform.CriticalErrorWipeImmediately):
            init_keystore(ks)
        # files are deleted
        files = [f[0] for f in os.ilistdir(TEST_DIR)]
        self.assertFalse("secret" in files)
        self.assertFalse("pin" in files)

    def test_pin_verification(self):
        """Correct PIN unlocks, incorrect PIN is rejected (L6 constant-time comparison)"""
        import hmac
        from helpers import tagged_hash

        ks = self.get_keystore()
        init_keystore(ks)
        pin = "1234"
        key = tagged_hash("pin", ks.secret)
        ks.pin = hmac.new(key=key, msg=pin.encode(), digestmod="sha256").digest()
        ks.save_state()

        # correct PIN unlocks and resets the attempt counter
        ks._unlock(pin)
        self.assertFalse(ks.is_locked)
        self.assertEqual(ks.pin_attempts_left, ks.pin_attempts_max)

        # wrong PIN is rejected and consumes one attempt, without wiping
        ks.lock()
        attempts_before = ks.pin_attempts_left
        with self.assertRaises(PinError):
            ks._unlock("0000")
        self.assertTrue(ks.is_locked)
        self.assertEqual(ks.pin_attempts_left, attempts_before - 1)

        # correct PIN still works afterwards
        ks._unlock(pin)
        self.assertFalse(ks.is_locked)

    def test_change_pin_file(self):
        """Test wipe exception if pin state changed"""
        # create keystore
        ks = self.get_keystore()
        init_keystore(ks)
        # load signed pin state
        with open(TEST_DIR+"/pin", "rb") as f:
            # a different value
            content = f.read()
        # set invalid value
        content = content[1:] + b"1"
        # write new state
        with open(TEST_DIR+"/pin", "wb") as f:
            # a different value
            f.write(content)
        ks = FlashKeyStore()
        # check it raises
        with self.assertRaises(platform.CriticalErrorWipeImmediately):
            init_keystore(ks)
        # files are deleted
        files = [f[0] for f in os.ilistdir(TEST_DIR)]
        self.assertFalse("secret" in files)
        self.assertFalse("pin" in files)
