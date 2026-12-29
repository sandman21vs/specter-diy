"""Host stream-prefix routing: binary payloads must not look like text commands.

Ported from SOURCE (tab5-esp tab5/tests/test_host_prefix.py, commits
6a1c02d0f + e8617d61e) with the end-to-end class adapted to TARGET's
FileURDecoder/data.txt reassembly flow.

The bug (user-reported on Tab5, found in SOURCE 2026-11-13): BaseApp
.get_prefix() reads the first 20 bytes of any host stream and, if a 0x20
byte appears in them, treats everything before the first space as a
command prefix (text commands like "sign <base64>"). A raw binary PSBT
whose first 20 bytes contain a 0x20 -- e.g. inside the prevout txid --
produced a binary "prefix" matching no command, so parse_stream()
returned (None, None) and the raw-PSBT magic check was never reached:
"Can't find matching app for this request". The trigger is data-dependent
(~3% of PSBTs). Two fixes, both applied to src/app.py and
src/apps/wallets/manager.py:

1. a command word must be printable ASCII (else: rewind, return None);
2. an unknown printable prefix rewinds and falls through to the raw-data
   detection (a UR:BYTES stream whose first payload byte is a space sits
   inside the 20-byte prefix window).

Classes 1-2 are verbatim ports; the fixture test.psbt is SOURCE's.
"""

import unittest
from io import BytesIO
from binascii import a2b_base64

from app import BaseApp
from apps.wallets.manager import WalletManager, PSBTView, SIGN_PSBT, SIGN_BCUR

HERE = __file__.rsplit("/", 1)[0] if "/" in __file__ else "tests"


class _NoSelf:
    pass


def _get_prefix(stream):
    prefix = BaseApp.get_prefix(_NoSelf(), stream)
    return prefix, stream.tell()


class _Shim:
    PSBTViewClass = PSBTView
    B64PSBT_PREFIX = b"cHNi"
    get_prefix = BaseApp.get_prefix


def _parse_stream(stream):
    return WalletManager.parse_stream(_Shim(), stream)


# First 20 bytes of a real PSBT that triggered "Can't find matching app":
# magic + unsigned_tx key (vlen 125) + tx version 2 + n_in 1 + first 7 bytes
# of the prevout txid, whose last byte is 0x20 (a space inside the window).
PSBT_HEAD_WITH_SPACE = (
    b"psbt\xff\x01\x00\x7d"
    b"\x02\x00\x00\x00"
    b"\x01"
    b"\x59\xd2\x67\x2b\xe5\x41\x20"
)


def _fixture_b64():
    with open(HERE + "/test.psbt", "rb") as f:
        return f.read().strip()


def _cleanup(path):
    import platform
    try:
        platform.delete_recursively(path)
    except OSError:
        pass


def _mkdirs(path):
    import os
    cur = ""
    for part in path.split("/"):
        cur = (cur + "/" + part) if cur else part
        try:
            os.mkdir(cur)
        except OSError:
            pass


def _bcur2_parts(data, part_len=300):
    """Real UR:CRYPTO-PSBT wire parts for `data` (SOURCE's helper, adapted:
    parts are encoded to bytes because TARGET's FileURDecoder consumes a
    binary stream)."""
    from qrencoder import CryptoPSBTEncoder
    from platform import maybe_mkdir

    test_dir = "testdir/qr_prefix"
    maybe_mkdir(test_dir)
    with open(test_dir + "/qr_bcur2.in", "wb") as f:
        f.write(data)
    with open(test_dir + "/qr_bcur2.in", "rb") as fin:
        enc = CryptoPSBTEncoder(fin, part_len=part_len, tempfile=test_dir + "/qr_bcur2")
    with enc:
        return [enc[i].encode() for i in range(len(enc))]


class TestGetPrefix(unittest.TestCase):
    def test_binary_with_space_is_not_a_prefix(self):
        stream = BytesIO(PSBT_HEAD_WITH_SPACE + b"\x06" * 32)
        prefix, pos = _get_prefix(stream)
        self.assertIsNone(prefix)
        self.assertEqual(pos, 0)

    def test_binary_without_space_is_not_a_prefix(self):
        stream = BytesIO(b"psbt\xff" + bytes([0x7D, 0x02, 0xE5] * 12))
        prefix, pos = _get_prefix(stream)
        self.assertIsNone(prefix)
        self.assertEqual(pos, 0)

    def test_text_command_prefix(self):
        stream = BytesIO(b"sign cHNiXXXX")
        prefix, pos = _get_prefix(stream)
        self.assertEqual(prefix, b"sign")
        self.assertEqual(pos, 5)

    def test_short_stream_without_space_returns_whole(self):
        stream = BytesIO(b"bitcoin:abc")
        prefix, pos = _get_prefix(stream)
        self.assertEqual(prefix, b"bitcoin:abc")
        self.assertEqual(pos, 11)

    def test_leading_space_is_not_a_prefix(self):
        stream = BytesIO(b" foo bar")
        prefix, pos = _get_prefix(stream)
        self.assertIsNone(prefix)
        self.assertEqual(pos, 0)


class TestParseStream(unittest.TestCase):
    def test_raw_psbt_with_space_byte(self):
        stream = BytesIO(PSBT_HEAD_WITH_SPACE + b"\x06" * 32)
        cmd, res = _parse_stream(stream)
        self.assertEqual(cmd, SIGN_PSBT)
        self.assertIs(res, stream)
        self.assertEqual(stream.tell(), 0)

    def test_raw_psbt_fixture(self):
        stream = BytesIO(a2b_base64(_fixture_b64()))
        cmd, _res = _parse_stream(stream)
        self.assertEqual(cmd, SIGN_PSBT)

    def test_base64_psbt(self):
        stream = BytesIO(_fixture_b64())
        cmd, _res = _parse_stream(stream)
        self.assertEqual(cmd, SIGN_PSBT)

    def test_sign_command(self):
        stream = BytesIO(b"sign " + _fixture_b64())
        cmd, res = _parse_stream(stream)
        self.assertEqual(cmd, SIGN_PSBT)
        self.assertEqual(res.tell(), 5)

    def test_bcur(self):
        stream = BytesIO(b"UR:BYTES/abcdef1234567890/data")
        cmd, _res = _parse_stream(stream)
        self.assertEqual(cmd, SIGN_BCUR)

    def test_unknown_text_prefix(self):
        stream = BytesIO(b"foo bar baz")
        cmd, res = _parse_stream(stream)
        self.assertIsNone(cmd)
        self.assertIsNone(res)

    def test_ur_bytes_with_space_in_payload(self):
        # A space in the first payload byte lands inside the 20-byte prefix
        # window: the printable "UR:BYTES/<hash>/" word must not stop the raw
        # detection -- it is a bcur PSBT, not an unknown command.
        stream = BytesIO(b"UR:BYTES/deadbeef/ cHNiXXXX")
        cmd, res = _parse_stream(stream)
        self.assertEqual(cmd, SIGN_BCUR)
        self.assertIs(res, stream)
        self.assertEqual(stream.tell(), 0)


class _FakeTrigger:
    """ Keeps QRHost._stop_scanner() off the serial UART when the scan
    completes headless (the real trigger is a scanner hardware pin)."""

    def on(self):
        pass

    def off(self):
        pass


class TestBcur2EndToEnd(unittest.TestCase):
    def test_scanned_bcur2_psbt_with_space_byte_matches_wallets(self):
        # Full on-wire path (TARGET adaptation): real bcur2 QR parts ->
        # QRHost.process_bcur2 -> FileURDecoder reassembly into
        # <host.path>/data.txt (the file the app dispatches on) -> the real
        # WalletManager.can_process must accept it (the call that used to
        # reject with "Can't find matching app for this request").
        # TARGET creates the decoder inside scan() (not __init__), so the
        # scanning state is set up manually, mirroring what scan() does
        # before its wait loop -- same approach as SOURCE's test.
        from microur.decoder import FileURDecoder
        from hosts.qr import QRHost
        from apps.wallets.manager import WalletManager
        from platform import maybe_mkdir

        test_dir = "testdir/qr_prefix"
        _cleanup(test_dir)
        maybe_mkdir(test_dir)
        try:
            psbt = PSBT_HEAD_WITH_SPACE + b"\x06" * 32
            parts = _bcur2_parts(psbt)
            host = QRHost(test_dir)
            host.scanning = True
            host.animated = False
            host.decoder = FileURDecoder(test_dir)
            host.trigger = _FakeTrigger()
            for p in parts[:-1]:
                self.assertFalse(host.process_bcur2(BytesIO(p)))
            self.assertTrue(host.process_bcur2(BytesIO(parts[-1])))
            with open(test_dir + "/data.txt", "rb") as f:
                self.assertEqual(f.read(), psbt)
            mgr = WalletManager(test_dir + "/wallets")
            with open(test_dir + "/data.txt", "rb") as f:
                self.assertTrue(mgr.can_process(f))
                self.assertEqual(f.tell(), 0)
        finally:
            _cleanup(test_dir)