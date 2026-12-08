import unittest
from io import BytesIO

from binascii import b2a_base64
from helpers import a2b_base64_stream, b2a_base64_stream


def _wrap(b64, width):
    # wrap base64 text at `width` columns like the `base64` CLI does
    return b"\n".join(b64[i:i + width] for i in range(0, len(b64), width))


class TestA2BBase64Stream(unittest.TestCase):
    def test_unwrapped_unchanged(self):
        # the existing path: unwrapped base64, a length that is not a
        # multiple of the 64-byte window, final group with padding
        raw = b"psbt\xff\x01\x02" + bytes(range(256)) * 3
        b64 = b2a_base64(raw).strip()
        out = BytesIO()
        l = a2b_base64_stream(BytesIO(b64), out)
        self.assertEqual(l, len(raw))
        self.assertEqual(out.getvalue(), raw)

    def test_76_column_wrapped_psbt(self):
        # standard 76-column wrap (base64 CLI / desktop tools / phone apps):
        # an internal newline inside a 64-byte window used to make the window
        # not a multiple of 4 -> ValueError in the sign flow
        raw = b"psbt\x00\x01" + bytes(range(256)) * 4
        b64 = b2a_base64(raw).strip()
        wrapped = _wrap(b64, 76)
        # (vendored unittest has no assertGreaterEqual)
        self.assertTrue(len(wrapped.split(b"\n")) >= 3)
        out = BytesIO()
        l = a2b_base64_stream(BytesIO(wrapped), out)
        self.assertEqual(l, len(raw))
        self.assertEqual(out.getvalue(), raw)

    def test_wrapped_trailing_newline(self):
        # the base64 CLI terminates the last (shorter than 76) line with \n
        raw = b"psbt\xff\xfe\xfd" * 100
        b64 = b2a_base64(raw).strip()
        wrapped = _wrap(b64, 76) + b"\n"
        out = BytesIO()
        a2b_base64_stream(BytesIO(wrapped), out)
        self.assertEqual(out.getvalue(), raw)

    def test_mixed_wrap_widths(self):
        # irregular line lengths (manual edits, different tools)
        raw = bytes(range(256)) * 7
        b64 = b2a_base64(raw).strip()
        pieces = [b64[0:10], b64[10:76], b64[76:78], b64[78:200], b64[200:]]
        wrapped = b"\n".join(p for p in pieces if p)
        out = BytesIO()
        a2b_base64_stream(BytesIO(wrapped), out)
        self.assertEqual(out.getvalue(), raw)

    def test_crlf_wrapped(self):
        # Windows-style line endings
        raw = b"psbt" + bytes(range(256)) * 2
        b64 = b2a_base64(raw).strip()
        wrapped = b"\r\n".join(b64[i:i + 76] for i in range(0, len(b64), 76))
        out = BytesIO()
        a2b_base64_stream(BytesIO(wrapped), out)
        self.assertEqual(out.getvalue(), raw)

    def test_invalid_trailing_partial_group_raises(self):
        # a tail that is not a full 4-char group (missing padding) must still
        # fail loudly, as before the wrap tolerance
        raw = b"psbt\xff\x01"
        b64 = b2a_base64(raw).strip()[:-1]  # chop one char: len % 4 != 0
        with self.assertRaises(ValueError):
            a2b_base64_stream(BytesIO(b64), BytesIO())

    def test_empty_input(self):
        out = BytesIO()
        self.assertEqual(a2b_base64_stream(BytesIO(b""), out), 0)
        self.assertEqual(out.getvalue(), b"")


class TestB2ABase64Stream(unittest.TestCase):
    def test_roundtrip_unwrapped(self):
        # encode direction is unaffected by wraps; round-trip through decode
        raw = b"psbt\x01" + bytes(range(256)) * 3
        enc = BytesIO()
        l = b2a_base64_stream(BytesIO(raw), enc)
        self.assertEqual(l, len(b2a_base64(raw).strip()))
        out = BytesIO()
        a2b_base64_stream(BytesIO(enc.getvalue()), out)
        self.assertEqual(out.getvalue(), raw)