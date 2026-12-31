"""The fingerprint tells the user which key is loaded and names stored keys"""
import asyncio
from unittest import TestCase
from unittest.mock import patch

import specter as specter_module
from keystore.flash import FlashKeyStore
from keystore.sdcard import SDKeyStore
from specter import Specter

MNEMONIC = "abandon " * 11 + "about"
FINGERPRINT = "73c5da0a"
OTHER = "zoo " * 11 + "wrong"


class Label:
    def __init__(self, text):
        self.text = text

    def set_text(self, text):
        self.text = text


class FakeMenu:
    def __init__(self, buttons, title=None, **kwargs):
        self.buttons = buttons
        self.title = Label(title)


class FakeGUI:
    """Runs `while_open` while a screen is shown, then presses `result`"""

    def __init__(self):
        self.shown = []
        self.while_open = None
        self.result = 3

    def show_screen(self, popup=False):
        async def fn(scr):
            self.shown.append(scr)
            if self.while_open is not None:
                await self.while_open()
            return self.result

        return fn

    def show_loader(self, *args, **kwargs):
        pass

    def hide_loader(self):
        pass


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


class MainMenuFingerprintTest(TestCase):
    def setUp(self):
        self.gui = FakeGUI()
        self.specter = Specter.__new__(Specter)
        self.specter.gui = self.gui
        self.specter.hosts = []
        self.specter.apps = []
        self.specter.keystore = make_keystore()
        self.specter._main_screen = None

        async def settingsmenu():
            return None

        self.specter.settingsmenu = settingsmenu
        patcher = patch.object(specter_module, "Menu", FakeMenu)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_title_shows_the_fingerprint(self):
        asyncio.run(self.specter.mainmenu())
        self.assertEqual(self.gui.shown[0].title.text, "Fingerprint: " + FINGERPRINT)

    def test_title_shows_the_passphrase_wallet(self):
        self.specter.keystore.set_mnemonic(password="secret")
        asyncio.run(self.specter.mainmenu())
        text = self.gui.shown[0].title.text
        self.assertEqual(text, "Fingerprint: " + self.specter.fingerprint.hex())
        self.assertNotIn(FINGERPRINT, text)

    def test_title_follows_a_key_loaded_by_a_host(self):
        async def import_other(stream, popup, show_fn):
            self.specter.keystore.set_mnemonic(OTHER, "")

        async def host_request():
            self.specter.maybe_import_mnemonic = import_other
            await self.specter.process_host_request(specter_module.BytesIO(b""))

        self.gui.while_open = host_request
        asyncio.run(self.specter.mainmenu())
        text = self.gui.shown[0].title.text
        self.assertNotIn(FINGERPRINT, text)
        self.assertEqual(text, "Fingerprint: " + self.specter.fingerprint.hex())

    def test_closed_menu_is_not_touched(self):
        asyncio.run(self.specter.mainmenu())
        self.assertIsNone(self.specter._main_screen)
