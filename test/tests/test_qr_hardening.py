import asyncio
from io import BytesIO

import platform

from unittest import TestCase

from hosts.core import HostError
from hosts.qr import QRHost
from microur.decoder import FileURDecoder


# Regression tests for the November 2026 audit QR-stream hardening
# (SOURCE 6ca5532e3, 0c36e8e1c; cap semantics from 131634839), adapted to
# the file-based QRHost of this port.
#
# Not ported from SOURCE's QR tests: they drive the Tab5 camera stack
# (FakeCam / qrdecode / CameraTransport), which does not exist here. The
# scan-start and bcur2-forged-header flows are exercised at logic level
# (direct process_* / scan() calls on a headless QRHost); the full
# on-device flows (real scanner frames through update()) remain for
# on-device verification.


def _cleanup(path):
    try:
        platform.delete_recursively(path)
    except:
        pass


def _mkdirs(path):
    """platform.maybe_mkdir is single-level here (failures swallowed), so
    nested test directories must be created parent-first."""
    parts = path.split("/")
    for i in range(1, len(parts) + 1):
        platform.maybe_mkdir("/".join(parts[:i]))


def _new_host(dirname):
    """A QRHost ready for process_* calls. QRHost() only sets animated /
    bcur2 / decoder inside scan(), so mirror that minimal state here
    (scanning=True so progress reads as in-flight)."""
    _cleanup(dirname)
    _mkdirs(dirname)
    host = QRHost(dirname)
    host.animated = False
    host.bcur2 = False
    host.decoder = None
    host.scanning = True
    return host


class TestQrPartTokenWindow(TestCase):
    """process_normal's token window must swallow the longest legitimate
    pMofN token whole (MAX_PART_TOKEN_LEN), not truncate at 10 chars."""

    DIR = "testdir/qr_token_window"

    def setUp(self):
        self.host = _new_host(self.DIR)

    def tearDown(self):
        _cleanup(self.DIR)

    def test_long_token_is_not_truncated(self):
        # "p10000of10000" is 13 chars: with the old max_len=10 window the
        # delimiter was missed (char=None) and the frame was mistaken for a
        # complete single code, killing the stream at its first frame.
        f = BytesIO(b"p10000of10000 hello")
        self.assertFalse(self.host.process_normal(f))
        self.assertTrue(self.host.animated)
        # the part file holds the payload after the "pMofN " token
        with open(self.DIR + "/p9999.txt", "rb") as f2:
            self.assertEqual(f2.read(), b"hello")

    def test_token_window_constant(self):
        # sanity: the window fits "p" + MAX_PARTS + "of" + MAX_PARTS whole
        from hosts.qr import MAX_PARTS, MAX_PART_TOKEN_LEN
        self.assertEqual(MAX_PARTS, 10000)
        self.assertEqual(
            MAX_PART_TOKEN_LEN, len("p%dof%d" % (MAX_PARTS, MAX_PARTS))
        )


class TestQrPartIndexCap(TestCase):
    """parse_prefix must reject part indices beyond MAX_PARTS (and m/n
    below 1) instead of letting a forged "of N" allocate a huge parts list
    or alias parts[-1]."""

    DIR = "testdir/qr_cap"

    def setUp(self):
        self.host = _new_host(self.DIR)

    def tearDown(self):
        _cleanup(self.DIR)

    def test_too_many_parts_rejected(self):
        self.assertRaises(HostError, self.host.parse_prefix, b"p1of10001")
        self.assertRaises(HostError, self.host.parse_prefix, b"p20000of20000")

    def test_zero_part_index_rejected(self):
        # m=0 would alias parts[-1]: a single "p0of1" frame would complete
        # a scan from one bogus file
        self.assertRaises(HostError, self.host.parse_prefix, b"p0of1")

    def test_valid_prefixes_still_parse(self):
        from hosts.qr import MAX_PARTS
        self.assertEqual(self.host.parse_prefix(b"p3of5"), (3, 5))
        self.assertEqual(self.host.parse_prefix(b"p1of10000"), (1, MAX_PARTS))
        self.assertEqual(self.host.parse_prefix(b"p10000of10000"), (10000, MAX_PARTS))


class TestQrProgressO1(TestCase):
    """progress must be an O(1) rounded float from the received-parts
    counter, not an O(n) list rebuild per GUI tick."""

    def test_progress_counts_received_parts(self):
        host = _new_host("testdir/qr_progress")
        try:
            # two-part stream, driven through process_normal like update()
            self.assertFalse(host.process_normal(BytesIO(b"p1of2 partone")))
            self.assertEqual(host.progress, 0.5)
            self.assertTrue(host.process_normal(BytesIO(b"p2of2 parttwo")))
            self.assertEqual(host.progress, 1)
            with open(host.path + "/data.txt", "rb") as f:
                self.assertEqual(f.read(), b"partoneparttwo")
        finally:
            _cleanup(host.path)

    def test_replayed_part_does_not_double_count(self):
        host = _new_host("testdir/qr_replay")
        try:
            host.process_normal(BytesIO(b"p1of2 partone"))
            # re-sent frame (scanner repeats the last code): must not count
            # twice, or progress overshoots 1.0
            host.process_normal(BytesIO(b"p1of2 partone"))
            self.assertEqual(host.progress, 0.5)
            host.process_normal(BytesIO(b"p2of2 parttwo"))
            self.assertEqual(host.progress, 1)
        finally:
            _cleanup(host.path)


class TestQrScanStartFailure(TestCase):
    """scan() must stop the scanner when _start_scanner() fails, instead of
    leaving it armed with no loop running to clean it up."""

    DIR = "testdir/qr_start_fail"

    def test_failed_start_stops_scanner(self):
        class FailStartHost(QRHost):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.stop_calls = 0

            def _start_scanner(self):
                raise RuntimeError("scanner start failed")

            def _stop_scanner(self):
                self.stop_calls += 1

        _cleanup(self.DIR)
        _mkdirs(self.DIR)
        host = FailStartHost(self.DIR)
        try:
            def _run():
                asyncio.run(host.scan())

            self.assertRaises(RuntimeError, _run)
            # the failure path must have run stop_scanning() -> _stop_scanner()
            self.assertEqual(host.stop_calls, 1)
            self.assertFalse(host.scanning)
        finally:
            _cleanup(self.DIR)


class TestQrBcur2ForgedHeader(TestCase):
    """process_bcur2 must turn a forged/corrupt UR header into a HostError
    (and stop the scan) instead of a raw AssertionError/ValueError traceback
    that kills the scan screen."""

    DIR = "testdir/qr_bcur2"

    def test_forged_header_raises_hosterror(self):
        host = _new_host(self.DIR)
        try:
            host.decoder = FileURDecoder(host.path)
            # decode_hrp asserts the "ur:" prefix -> AssertionError branch
            self.assertRaises(HostError, host.process_bcur2,
                              BytesIO(b"not-a-ur-header-0000"))
            self.assertFalse(host.scanning)
            # non-numeric seq -> int() ValueError branch; the decoder's
            # state must not be poisoned by the first bad frame either
            host.scanning = True
            self.assertRaises(HostError, host.process_bcur2,
                              BytesIO(b"ur:crypto-psbt/x-y/z"))
            self.assertFalse(host.scanning)
        finally:
            _cleanup(host.path)