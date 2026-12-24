"""A key that is loaded into memory, as the screens see it"""
from binascii import hexlify


class Seed:
    """
    A passphrase makes a separate entry in this interface, so it is fixed once
    the entry exists.
    """

    def __init__(self, label, mnemonic, fingerprint, is_backed_up=False, passphrase=None):
        self.label = label
        self.mnemonic = mnemonic
        self.raw_fingerprint = fingerprint
        self.passphrase = passphrase
        # passphrase that raw_fingerprint belongs to
        self.applied = ""
        self.is_backed_up = is_backed_up
        self.has_been_synched = False
        # the firmware does not keep track of where a key came from
        self.bip85_depth = 0

    @property
    def passphrase_active(self):
        return bool(self.passphrase)

    @passphrase_active.setter
    def passphrase_active(self, value):
        if not value:
            self.passphrase = None

    def secret(self):
        """The passphrase in use right now"""
        return self.passphrase or ""

    @property
    def fingerprint(self):
        return hexlify(self.raw_fingerprint).decode()

    def get_fingerprint(self):
        return self.fingerprint

    @staticmethod
    def get_fingerprints(seeds):
        """Return list of fingerprints for a list of seeds."""
        return [seed.get_fingerprint() for seed in seeds]
