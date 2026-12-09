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