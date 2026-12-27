"""The fingerprint names stored keys"""
import asyncio
from unittest import TestCase
from unittest.mock import patch

from keystore.flash import FlashKeyStore
from keystore.sdcard import SDKeyStore

MNEMONIC = "abandon " * 11 + "about"
FINGERPRINT = "73c5da0a"


def make_keystore(cls=FlashKeyStore, mnemonic=MNEMONIC, password=""):
    keystore = cls()
    keystore.show_loader = lambda *args, **kwargs: None
    keystore.set_mnemonic(mnemonic, password)
    return keystore


class SuggestedNameTest(TestCase):
    def test_is_the_fingerprint(self):
        for cls in (FlashKeyStore, SDKeyStore):
            self.assertEqual(make_keystore(cls).suggested_name(), FINGERPRINT)

    def test_ignores_the_passphrase(self):
        # the passphrase is not stored with the key
        keystore = make_keystore(password="secret")
        self.assertNotEqual(keystore.fingerprint.hex(), FINGERPRINT)
        self.assertEqual(keystore.suggested_name(), FINGERPRINT)

    def test_save_offers_no_word_of_the_phrase(self):
        for cls in (FlashKeyStore, SDKeyStore):
            keystore = make_keystore(cls)
            keystore._is_locked = False
            offered = []

            async def get_input(suggestion=""):
                offered.append(suggestion)

            async def get_keypath(**kwargs):
                return "/flash"

            keystore.get_input = get_input
            keystore.get_keypath = get_keypath
            with patch.object(cls, "is_locked", False):
                asyncio.run(keystore.save_mnemonic())
            self.assertEqual(offered, [FINGERPRINT])
