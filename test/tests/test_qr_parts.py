from unittest import TestCase
from io import BytesIO
from .util import TEST_DIR, clear_testdir
import platform
from hosts.core import HostError
from hosts.qr import QRHost, MAX_PARTS


class scanner(QRHost):
    """QRHost without its serial port"""

    def __init__(self):
        self.path = TEST_DIR
        self.animated = False
        self.parts = None

    def stop_scanning(self):
        pass

    def _stop_scanner(self):
        pass


def result():
    with open(TEST_DIR + "/data.txt", "rb") as f:
        return f.read()


class QRPartsTest(TestCase):
    def setUp(self):
        clear_testdir()
        platform.maybe_mkdir(TEST_DIR)

    def tearDown(self):
        clear_testdir()

    def test_parts_in_any_order(self):
        host = scanner()
        self.assertFalse(host.process_normal(BytesIO(b"p2of3 bb")))
        self.assertFalse(host.process_normal(BytesIO(b"p3of3 cc")))
        self.assertTrue(host.process_normal(BytesIO(b"p1of3 aa")))
        self.assertEqual(result(), b"aabbcc")

    def test_most_parts(self):
        host = scanner()
        self.assertFalse(host.process_normal(BytesIO(b"p1of%d aa" % MAX_PARTS)))
        self.assertEqual(len(host.parts), MAX_PARTS)

    def test_too_many_parts(self):
        # not an animated code: it is passed on as it is
        for code in (b"p1of%d aa" % (MAX_PARTS + 1), b"p1of99999 aa"):
            host = scanner()
            self.assertTrue(host.process_normal(BytesIO(code)))
            self.assertFalse(host.animated)
            self.assertEqual(result(), code)

    def test_part_number_out_of_range(self):
        for prefix in (b"p0of3", b"p4of3", b"p-1of3", b"p0of0"):
            with self.assertRaises(HostError):
                scanner().parse_prefix(prefix)

    def test_part_zero_does_not_replace_the_last(self):
        host = scanner()
        host.process_normal(BytesIO(b"p1of2 aa"))
        with self.assertRaises(HostError):
            host.process_normal(BytesIO(b"p0of2 zz"))
        self.assertEqual(host.parts[1], None)
