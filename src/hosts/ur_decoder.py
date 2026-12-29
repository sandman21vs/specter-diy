"""Decoder for animated UR codes, for large transactions too.

After the first round, wallets like Sparrow only show parts that mix several
fragments of the message (fountain code). The decoder in microur keeps every
combination it derives from them. Their number can double with every new part:
a transaction in 45 parts gets to tens of thousands of them, and the device
becomes slower and slower until the scan stops.

This one solves the parts like a system of linear equations. It never keeps
more parts than the message has fragments, and needs fewer of them.
"""

import os
from binascii import crc32
from io import BytesIO

from microur.decoder import FileURDecoder as MicroURDecoder
from microur.util.ur import decode_hrp, decode_write

# The number of parts comes from the QR code
MAX_PARTS = 1000


class FileURDecoder(MicroURDecoder):
    def __init__(self, tmpdir, *args, **kwargs):
        super().__init__(tmpdir, *args, **kwargs)
        self._header = None
        # All stored parts, one after another. Removed with the other .tmp
        # files by the next decoder.
        self._parts_file = self._join("parts.tmp")
        # lowest fragment of a row: (its fragments, the stored parts it is the
        # XOR of). Both are bit masks, the first one starts at the lowest
        # fragment. The keys are small numbers on purpose: in MicroPython,
        # large ones make a dict slow.
        self._rows = {}

    def read_part(self, stream) -> bool:
        start = stream.tell()
        ur_type, seq_num, seq_len = decode_hrp(stream)
        if seq_len == 1:
            stream.seek(start)
            return super().read_part(stream)
        assert 1 < seq_len <= MAX_PARTS
        assert self.ur_type is None or self.ur_type == ur_type
        payload = BytesIO()
        fragments, num, *header = decode_write(stream, payload, self.scratch)
        payload = payload.getvalue()
        assert num == seq_num
        assert header[0] == seq_len
        assert self._header is None or self._header == header
        _, msg_len, checksum, payload_len = header
        assert len(payload) == payload_len
        assert payload_len * (seq_len - 1) < msg_len <= payload_len * seq_len
        self.ur_type = ur_type
        self._header = header
        self.seq_len = seq_len
        self.msg_len = msg_len
        self.checksum = checksum
        self.payload_len = payload_len
        if self._add(fragments, payload) and len(self._rows) == seq_len:
            self._is_complete = self._combine() == msg_len
            if not self._is_complete:
                # wrong checksum: go on scanning from the beginning
                self._rows = {}
        return self.is_complete

    def _add(self, fragments, payload):
        """Stores the part, returns False if it says nothing new"""
        mask = 0
        for i in fragments:
            mask |= 1 << i
        parts = 1 << len(self._rows)
        i = 0
        while mask:
            if mask & 1:
                row = self._rows.get(i)
                if row is None:
                    with open(self._parts_file, "ab" if self._rows else "wb") as f:
                        f.write(payload)
                    self._rows[i] = (mask, parts)
                    return True
                mask ^= row[0]
                parts ^= row[1]
            mask >>= 1
            i += 1
        return False

    def _solve(self):
        """Returns the parts to XOR for every fragment, as bit masks"""
        solved = [0] * self.seq_len
        for i in range(self.seq_len - 1, -1, -1):
            mask, parts = self._rows[i]
            other = i
            while mask > 1:
                mask >>= 1
                other += 1
                if mask & 1:
                    parts ^= solved[other]
            solved[i] = parts
        return solved

    def _combine(self):
        """Writes the message, returns its length or 0 if it is not valid"""
        solved = self._solve()
        crc = 0
        written = 0
        with open(self._parts_file, "rb") as f:
            with self.open(frozenset({self.seq_len}), "w") as out:
                for parts in solved:
                    val = 0
                    pos = 0
                    while parts:
                        if parts & 1:
                            f.seek(pos * self.payload_len)
                            val ^= int.from_bytes(f.read(self.payload_len), "big")
                        parts >>= 1
                        pos += 1
                    b = val.to_bytes(self.payload_len, "big")
                    b = b[: self.msg_len - written]
                    crc = crc32(b, crc)
                    written += out.write(b)
        os.remove(self._parts_file)
        return written if (crc & 0xFFFFFFFF) == self.checksum else 0

    @property
    def progress(self):
        if self.is_complete:
            return 1
        if self.seq_len is None:
            return 0
        # rounded down, 100% is for the complete message
        return (100 * len(self._rows) // self.seq_len) / 100
