"""The SD card is noticed when it is taken out and put back in.

The board has no card-detect pin, so pyb.SDCard.present() asks the card itself.
machine.SDCard keeps the state of the card it initialised, and its readblocks()
does not raise on a failed read: it returns 0 on success and -EIO on failure.

    python3 -m unittest discover -s test/tests_native -p "test_sdcard_present.py"
"""
import importlib.util
import os
import sys
import types
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
PYB = os.path.join(HERE, "..", "..", "ports", "esp32p4", "lib", "pyb.py")


class Slot:
    """The physical slot. Every insertion needs a new initialisation."""

    def __init__(self):
        self.inserted = 1
        self.drivers = 0  # open drivers, they hold the LDO of the slot

    def remove(self):
        self.inserted = None

    def insert(self, number=2):
        self.inserted = number


def _load_pyb(slot):
    class Driver:
        """Behaves like machine_sdcard.c"""

        def __init__(self, **kwargs):
            if slot.drivers:
                raise OSError("esp_ldo_acquire_channel: already in use")
            slot.drivers += 1
            self.card = None

        def info(self):
            if self.card is None:
                if slot.inserted is None:
                    raise OSError(5)
                self.card = slot.inserted
            return (512 * 1000, 512)

        def readblocks(self, block_num, buf):
            if self.card is not None and self.card == slot.inserted:
                return 0
            return -5

        def deinit(self):
            slot.drivers -= 1

    micropython = types.ModuleType("micropython")
    micropython.const = lambda value: value
    machine = mock.MagicMock()
    machine.SDCard = Driver
    modules = {"machine": machine, "micropython": micropython}
    with mock.patch.dict(sys.modules, modules):
        spec = importlib.util.spec_from_file_location("esp32p4_pyb_sd", PYB)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return module


class SDCardPresentTest(unittest.TestCase):
    def setUp(self):
        self.slot = Slot()
        self.sd = _load_pyb(self.slot).SDCard()

    def readable(self):
        return self.sd.readblocks(0, bytearray(512)) == 0

    def test_card_in_slot(self):
        self.assertTrue(self.sd.present())
        self.assertTrue(self.sd.present())
        self.assertTrue(self.readable())

    def test_no_card(self):
        self.slot.remove()
        self.assertFalse(self.sd.present())
        self.assertEqual(self.slot.drivers, 0)

    def test_removed_card_is_noticed(self):
        self.assertTrue(self.sd.present())
        self.slot.remove()
        self.assertFalse(self.sd.present())
        self.assertEqual(self.slot.drivers, 0)

    def test_card_put_back_is_usable(self):
        # nothing asked for the card while it was out
        self.assertTrue(self.sd.present())
        self.slot.remove()
        self.slot.insert()
        self.assertTrue(self.sd.present())
        self.assertTrue(self.readable())

    def test_card_put_back_after_removal_was_noticed(self):
        self.assertTrue(self.sd.present())
        self.slot.remove()
        self.assertFalse(self.sd.present())
        self.slot.insert()
        self.assertTrue(self.sd.present())
        self.assertTrue(self.readable())


if __name__ == "__main__":
    unittest.main()
