"""A single UR:BYTES code is asked for again and again by the animation"""
from io import BytesIO
from unittest import TestCase

import platform
from qrencoder import LegacyBCUREncoder
from .util import TEST_DIR, clear_testdir


class LegacyURTest(TestCase):
    def setUp(self):
        clear_testdir()
        platform.maybe_mkdir(TEST_DIR)

    def tearDown(self):
        clear_testdir()

    def test_single_code_can_be_shown_again(self):
        with LegacyBCUREncoder(BytesIO(b"psbt\xff" + bytes(40)), 800, TEST_DIR + "/ur") as enc:
            self.assertEqual(len(enc), 1)
            first = enc[0]
            self.assertTrue(len(first) > len("UR:BYTES/") + 45)
            self.assertEqual(enc[0], first)
            self.assertEqual(enc[1], first)
