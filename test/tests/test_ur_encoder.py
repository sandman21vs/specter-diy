"""CryptoPSBTEncoder must feed UREncoder raw bytes.

QREncoder.__enter__ opens the converted tempfile in the class FILE_MODE.
The base "r" is text on these ports (reads decode), which is right for the
string-assembling Base64/LegacyBCur encoders -- their parts are formatted
with the read chunks -- but wrong for CryptoPSBTEncoder: UREncoder hashes
the stream's raw bytes, and binary PSBT content raised a bare
"UnicodeError" at microur/encoder.py:36. Reproduced on both the unix
harness and the Tab5 device with synthetic data (2026-12-09, user-reported
on transaction Confirm -> signed-PSBT QR display). SOURCE (tab5-esp) hit
the same bug and fixed it with exactly this FILE_MODE seam -- this port
mirrors that proven fix. The parts themselves
must stay str (bytewords ASCII) -- the QR component formats them.
"""

import os

from io import BytesIO

from unittest import TestCase

import platform

from qrencoder import Base64QREncoder, CryptoPSBTEncoder


def _cleanup(path):
    try:
        platform.delete_recursively(path)
    except OSError:
        pass


def _mkdirs(path):
    cur = ""
    for part in path.split("/"):
        cur = (cur + "/" + part) if cur else part
        try:
            os.mkdir(cur)
        except OSError:
            pass


class TestCryptoPsbtEncoderBinaryStream(TestCase):
    def setUp(self):
        self.path = "testdir/ur_encoder"
        _cleanup(self.path)
        _mkdirs(self.path)

    def tearDown(self):
        _cleanup(self.path)

    def test_multipart_parts_are_str_with_ur_prefix(self):
        # 5 KiB psbt-ish payload with every byte value exercised
        data = b"psbt\xff" + bytes((i * 7 + 13) & 0xFF for i in range(5000))
        with CryptoPSBTEncoder(BytesIO(data), tempfile=self.path + "/qrtmp") as enc:
            self.assertTrue(len(enc) >= 1, "no parts produced")
            part = enc[0]
            self.assertTrue(
                type(part) is str, "part type %r != str" % (type(part),)
            )
            self.assertTrue(
                part.startswith("UR:CRYPTO-PSBT/"),
                "part %r lacks the UR prefix" % (part[:20],),
            )
            last = enc[len(enc) - 1]
            self.assertTrue(type(last) is str, "last part type %r != str" % (type(last),))

    def test_small_payload_parts_are_str(self):
        data = b"psbt\xff" + bytes(50)
        with CryptoPSBTEncoder(BytesIO(data), tempfile=self.path + "/qrtmp") as enc:
            self.assertTrue(len(enc) >= 1, "no parts produced")
            for idx in range(len(enc)):
                part = enc[idx]
                self.assertTrue(
                    type(part) is str, "part %d type %r != str" % (idx, type(part))
                )

    def test_base64_encoder_still_reads_text(self):
        # the FILE_MODE fix must not regress the string encoders
        data = b"psbt\xff" + bytes((i * 7 + 13) & 0xFF for i in range(2000))
        with Base64QREncoder(BytesIO(data), tempfile=self.path + "/qrtmp") as enc:
            part = enc[0]
            self.assertTrue(type(part) is str, "part type %r != str" % (type(part),))
            self.assertTrue(part.startswith("p1of"), "part %r lacks p1ofN prefix" % (part[:8],))


class TestCryptoPsbtEncoderLargeRoundtrip(TestCase):
    """Large-payload (multipart) QR round-trip through FileURDecoder.

    Ported from SOURCE (tab5-esp tab5/tests/test_qrencoder.py:45-49
    test_large_payload), rewritten on TARGET's FileURDecoder: SOURCE's
    round-trips feed URDecoder.process_part, but TARGET's QR flow hands parts
    to FileURDecoder.read_part and reassembles via result() -- the path
    test_host_prefix.TestBcur2EndToEnd exercises end to end. The small-payload
    case is already covered there; this adds the multipart (>= 3 parts) case
    that only a large payload produces. The encoder wraps the payload in a cbor
    byte-string header (microur/encoder.py:25-26), so the reassembled bytes are
    cbor.encode_uint(len(data), CBOR_BYTES) + data.
    """

    def setUp(self):
        self.path = "testdir/qr_roundtrip"
        _cleanup(self.path)
        _mkdirs(self.path)

    def tearDown(self):
        _cleanup(self.path)

    def _parts(self, data, part_len=300):
        # Real UR:CRYPTO-PSBT wire parts for `data` -- test_host_prefix's
        # _bcur2_parts pattern, replicated (parts encoded to bytes because
        # FileURDecoder.read_part consumes a binary stream). The encoder needs
        # a real tempfile path: QREncoder.__init__ opens it for writing and
        # __enter__ reopens it for reading (FILE_MODE).
        with open(self.path + "/qrtmp.in", "wb") as f:
            f.write(data)
        with open(self.path + "/qrtmp.in", "rb") as fin:
            enc = CryptoPSBTEncoder(
                fin, part_len=part_len, tempfile=self.path + "/qrtmp"
            )
        with enc:
            return [enc[i].encode() for i in range(len(enc))]

    def test_large_payload_multipart_roundtrip(self):
        from microur.decoder import FileURDecoder
        from microur.util import cbor

        data = b"psbt" + bytes(range(256)) * 4  # 1028 bytes -> >= 3 parts
        parts = self._parts(data)
        self.assertTrue(len(parts) >= 3, "expected >= 3 parts, got %d" % len(parts))
        decoder = FileURDecoder(self.path)
        for p in parts:
            decoder.read_part(BytesIO(p))
        self.assertTrue(decoder.is_complete)
        with decoder.result() as res:
            out = res.read()
        expected = cbor.encode_uint(len(data), cbor.CBOR_BYTES) + data
        self.assertEqual(out, expected)