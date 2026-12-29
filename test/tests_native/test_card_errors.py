"""Errors of the smartcard and the SD card tell the user what to do."""
import asyncio
from unittest import TestCase
from unittest.mock import patch

import platform
from uscard import SmartcardException
from keystore.core import KeyStoreError
from keystore.javacard.applets.applet import ISOException
from keystore.javacard.applets.memorycard import MemoryCardApplet
from keystore.memorycard import MemoryCard
from keystore.sdcard import SDKeyStore
from specter import Specter

EIO = 5


class FakeConnection:
    """A reader with a card that answers `sw` to every request"""

    T1_protocol = 1

    def __init__(self, sw=b"\x90\x00", connect_error=None, transmit_error=None):
        self.sw = sw
        self.connect_error = connect_error
        self.transmit_error = transmit_error
        self.inserted = True

    def isCardInserted(self):
        return self.inserted

    def connect(self, protocol):
        if self.connect_error is not None:
            raise self.connect_error

    def transmit(self, apdu):
        if self.transmit_error is not None:
            raise self.transmit_error
        return self.sw


class SmartcardErrorTest(TestCase):
    def error(self, connection):
        with patch.object(MemoryCard, "connection", connection):
            keystore = MemoryCard()
            keystore.show_loader = lambda *args, **kwargs: None
            with self.assertRaises(KeyStoreError) as caught:
                asyncio.run(keystore.check_card())
        self.assertFalse(keystore.connected)
        return str(caught.exception)

    def test_card_does_not_answer(self):
        # upside down, not fully inserted or broken
        for e in (SmartcardException("no ATR"), IndexError()):
            self.assertIn("not responding", self.error(FakeConnection(connect_error=e)))

    def test_card_stops_answering(self):
        connection = FakeConnection(transmit_error=SmartcardException("timeout"))
        self.assertIn("not responding", self.error(connection))

    def test_card_without_the_applet(self):
        for sw in (b"\x6a\x82", b"\x69\x99"):
            message = self.error(FakeConnection(sw))
            self.assertIn("does not have the Specter applet", message)

    def test_other_answers_are_not_a_missing_applet(self):
        message = self.error(FakeConnection(b"\x6f\x00"))
        self.assertIn("6f00", message)
        self.assertNotIn("applet", message)

    def test_card_removed(self):
        connection = FakeConnection()

        def connect(protocol):
            connection.inserted = False
            raise SmartcardException("card is not connected")

        connection.connect = connect
        self.assertIn("was removed", self.error(connection))

    def test_card_fails_after_the_selection(self):
        for e in (SmartcardException("timeout"), ISOException("6f00")):
            with patch.object(MemoryCardApplet, "select", lambda self: None), \
                 patch.object(MemoryCardApplet, "open_secure_channel", side_effect=e):
                self.assertIn("The smartcard", self.error(FakeConnection()))


class StartWithUnusableCardTest(TestCase):
    """At startup another storage takes over, but not without a word"""

    def start(self, connection):
        alerts = []

        class GUI:
            async def alert(self, title, msg, **kwargs):
                alerts.append(title + msg)

        specter = Specter.__new__(Specter)
        specter.gui = GUI()
        specter.keystores = [MemoryCard, SDKeyStore]
        with patch.object(MemoryCard, "connection", connection), \
             patch.object(MemoryCard, "problem", None):
            asyncio.run(specter.select_keystore())
            # NFC found no card: the choice is made again
            asyncio.run(specter.select_keystore())
        self.assertIsInstance(specter.keystore, SDKeyStore)
        return alerts

    def test_card_does_not_answer(self):
        e = SmartcardException("no ATR")
        alerts = self.start(FakeConnection(connect_error=e))
        self.assertEqual(len(alerts), 1)
        self.assertIn("not responding", alerts[0])

    def test_card_without_the_applet(self):
        alerts = self.start(FakeConnection(b"\x6a\x82"))
        self.assertEqual(len(alerts), 1)
        self.assertIn("does not have the Specter applet", alerts[0])

    def test_no_card(self):
        connection = FakeConnection()
        connection.inserted = False
        self.assertEqual(self.start(connection), [])


class FakeSlot:
    def present(self):
        return True

    def power(self, state):
        pass


class SDCardErrorTest(TestCase):
    def setUp(self):
        self.sd = platform.SDCard(FakeSlot())
        self.mount_error = self.umount_error = None

        def mount(*args):
            if self.mount_error is not None:
                raise self.mount_error

        def umount(*args):
            if self.umount_error is not None:
                raise self.umount_error

        for name, fn in (("mount", mount), ("umount", umount), ("sync", lambda: None)):
            patcher = patch.object(platform.os, name, fn, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def use(self, error=None):
        with self.sd:
            if error is not None:
                raise error

    def test_no_error(self):
        self.use()

    def test_read_fails(self):
        with self.assertRaises(platform.SDCardError):
            self.use(OSError(EIO))

    def test_mount_fails(self):
        self.mount_error = OSError(EIO)
        with self.assertRaises(platform.SDCardError):
            self.use()

    def test_unmount_fails(self):
        self.umount_error = OSError(EIO)
        with self.assertRaises(platform.SDCardError):
            self.use()

    def test_other_errors_stay_as_they_are(self):
        for error in (OSError(28), ValueError("x"), KeyStoreError("x")):
            with self.assertRaises(type(error)) as caught:
                self.use(error)
            self.assertIs(caught.exception, error)

    def test_first_error_wins(self):
        self.umount_error = OSError(EIO)
        error = ValueError("x")
        with self.assertRaises(ValueError):
            self.use(error)
