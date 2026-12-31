"""Animated UR codes: the sender changes the density during the scan.

Sparrow splits the transaction into a different number of parts then. The
parts collected so far are useless, but the scan has to go on.
"""

from unittest import TestCase
from io import BytesIO

import platform
from hosts.qr import QRHost, SUCCESS
from microur.decoder import FileURDecoder
from microur.encoder import UREncoder
from qrencoder import CryptoPSBTEncoder

TEST_DIR = "testdir/qr_density"

PSBT = b"psbt\xff" + bytes([(7 * i + i // 256) % 256 for i in range(1500)])
# same length, other content: only the checksum differs
OTHER = PSBT[:-1] + bytes([PSBT[-1] ^ 1])


class FakeTrigger:
    def on(self):
        pass

    def off(self):
        pass


def ur_parts(data, part_len):
    fname = TEST_DIR + "/enc"
    with open(fname, "wb") as f:
        f.write(data)
    with open(fname, "rb") as f:
        with CryptoPSBTEncoder(f, part_len=part_len, tempfile=fname + "_qr") as enc:
            return [enc[i].encode() for i in range(len(enc))]


class QRDensityTest(TestCase):
    def setUp(self):
        platform.maybe_mkdir("testdir")
        platform.maybe_mkdir(TEST_DIR)
        # what scan() prepares before it waits for data
        self.host = QRHost(TEST_DIR)
        self.host.trigger = FakeTrigger()
        self.host.decoder = FileURDecoder(TEST_DIR)

    def tearDown(self):
        platform.delete_recursively(TEST_DIR, include_self=True)

    def scan(self, parts):
        """Returns the number of parts it took, None if not complete"""
        for i, part in enumerate(parts):
            if self.host.process_bcur2(BytesIO(part)):
                return i + 1
        return None

    def check_result(self, data):
        with open(TEST_DIR + "/data.txt", "rb") as f:
            self.assertEqual(f.read(), data)

    def test_unchanged_density(self):
        parts = ur_parts(PSBT, 300)
        self.assertTrue(len(parts) > 2)
        self.assertEqual(self.scan(parts), len(parts))
        self.check_result(PSBT)

    def test_more_parts(self):
        high, medium = ur_parts(PSBT, 600), ur_parts(PSBT, 200)
        self.assertTrue(1 < len(high) < len(medium))
        self.assertEqual(self.scan(high[:-1]), None)
        self.assertEqual(self.scan(medium), len(medium))
        self.check_result(PSBT)

    def test_fewer_parts(self):
        high, medium = ur_parts(PSBT, 600), ur_parts(PSBT, 200)
        self.assertEqual(self.scan(medium[:-1]), None)
        self.assertEqual(self.scan(high), len(high))
        self.check_result(PSBT)

    def test_single_part(self):
        # our own encoder always makes at least two parts
        enc = UREncoder(UREncoder.CRYPTO_PSBT, BytesIO(PSBT), 5000)
        self.assertEqual(enc.seq_len, 1)
        single = [enc.get_part(0).encode()]
        self.assertEqual(self.scan(ur_parts(PSBT, 300)[:-1]), None)
        self.assertEqual(self.scan(single), 1)
        self.check_result(PSBT)

    def test_late_part_of_the_old_density(self):
        high, medium = ur_parts(PSBT, 600), ur_parts(PSBT, 200)
        self.assertEqual(self.scan(high[:-1] + medium[:1] + high[:1]), None)
        self.assertEqual(self.scan(medium), len(medium))
        self.check_result(PSBT)

    def test_other_transaction_is_not_mixed_in(self):
        first, second = ur_parts(PSBT, 300), ur_parts(OTHER, 300)
        self.assertEqual(len(first), len(second))
        self.assertEqual(self.scan(first[:-1]), None)
        self.assertEqual(self.scan(second), len(second))
        self.check_result(OTHER)

    def test_scanner_response_before_the_part(self):
        # a serial scanner can put its response in front of the data
        high, medium = ur_parts(PSBT, 600), ur_parts(PSBT, 200)
        self.assertEqual(self.scan(high[:-1]), None)
        with open(self.host.tmpfile, "wb") as f:
            f.write(SUCCESS + medium[0])
        self.assertFalse(self.host.process_chunk())
        self.assertEqual(self.scan(medium[1:]), len(medium) - 1)
        self.check_result(PSBT)

    def test_invalid_part_still_fails(self):
        parts = ur_parts(PSBT, 300)
        self.assertEqual(self.scan(parts[:1]), None)
        # part number in the header and in the data disagree
        bad = parts[1].replace(b"/2-", b"/3-")
        self.assertTrue(bad != parts[1])
        with self.assertRaises(AssertionError):
            self.host.process_bcur2(BytesIO(bad))
