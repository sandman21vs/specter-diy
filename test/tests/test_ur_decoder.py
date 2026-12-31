"""Animated UR codes in many parts, with parts the camera missed."""

from unittest import TestCase
from io import BytesIO

import platform
from hosts.ur_decoder import FileURDecoder, MAX_PARTS
from microur.encoder import UREncoder
from microur.util import cbor

TEST_DIR = "testdir/ur_decoder"

PSBT = b"psbt\xff" + bytes([(7 * i + i // 256) % 256 for i in range(4000)])


class URDecoderTest(TestCase):
    def setUp(self):
        platform.maybe_mkdir("testdir")
        platform.maybe_mkdir(TEST_DIR)
        self.decoder = FileURDecoder(TEST_DIR)
        # 41 parts
        self.encoder = UREncoder(UREncoder.CRYPTO_PSBT, BytesIO(PSBT), 100)
        self.num = self.encoder.seq_len

    def tearDown(self):
        platform.delete_recursively(TEST_DIR, include_self=True)

    def read(self, idx):
        return self.decoder.read_part(BytesIO(self.encoder.get_part(idx).encode()))

    def scan(self, indexes):
        """Returns the number of parts it took, None if not complete"""
        progress = self.decoder.progress
        for i, idx in enumerate(indexes):
            if self.read(idx):
                self.assertEqual(self.decoder.progress, 1)
                return i + 1
            self.assertTrue(progress <= self.decoder.progress < 1)
            progress = self.decoder.progress
            # the old decoder got to thousands
            self.assertTrue(len(self.decoder._rows) <= self.num)
        return None

    def check_result(self):
        with self.decoder.result() as f:
            self.assertEqual(cbor.read_bytes_len(f), len(PSBT))
            # assertEqual formats both values, too much for a small heap
            self.assertTrue(f.read() == PSBT)

    def test_first_round(self):
        self.assertEqual(self.scan(range(self.num)), self.num)
        self.check_result()

    def test_any_order_and_repeated(self):
        order = list(range(0, self.num, 2)) * 2 + list(range(self.num - 1, -1, -1))
        self.assertTrue(self.scan(order) is not None)
        self.check_result()

    def test_scan_starts_after_the_first_round(self):
        took = self.scan(range(self.num, 4 * self.num))
        self.assertTrue(took is not None and took < self.num + 15)
        self.check_result()

    def test_half_of_the_parts_missed(self):
        # not every second one: 0, 3, 4, 7, 8, ...
        seen = [i for i in range(6 * self.num) if i % 4 in (0, 3)]
        took = self.scan(seen)
        self.assertTrue(took is not None and took < self.num + 15)
        self.check_result()

    def test_single_part(self):
        self.encoder = UREncoder(UREncoder.CRYPTO_PSBT, BytesIO(PSBT), 5000)
        self.assertEqual(self.encoder.seq_len, 1)
        self.assertTrue(self.read(0))
        self.check_result()

    def test_wrong_data_is_not_accepted(self):
        good = self.encoder.get_part(5)
        # one byte of the payload, the header stays the same
        pos = len(good) - 40
        bad = good[:pos] + ("AE" if good[pos : pos + 2] != "AE" else "AD") + good[pos + 2 :]
        self.assertFalse(self.decoder.read_part(BytesIO(bad.encode())))
        self.assertEqual(self.scan(i for i in range(self.num - 1) if i != 5), None)
        # complete, but the checksum of the message is wrong
        self.assertFalse(self.read(self.num - 1))
        self.assertEqual(self.decoder.progress, 0)
        # the scan goes on and starts over
        self.assertEqual(self.scan(range(self.num)), self.num)
        self.check_result()

    def test_part_of_another_code(self):
        self.assertEqual(self.scan(range(5)), None)
        other = UREncoder(UREncoder.CRYPTO_PSBT, BytesIO(PSBT[:-1] + b"\x00"), 100)
        with self.assertRaises(AssertionError):
            self.decoder.read_part(BytesIO(other.get_part(7).encode()))
        # it did not change anything
        self.assertEqual(self.scan(range(5, self.num)), self.num - 5)
        self.check_result()

    def test_too_many_parts(self):
        for num in (0, MAX_PARTS + 1, 99999999):
            part = self.encoder.get_part(0).replace("/1-%d/" % self.num, "/1-%d/" % num)
            with self.assertRaises(AssertionError):
                self.decoder.read_part(BytesIO(part.encode()))
