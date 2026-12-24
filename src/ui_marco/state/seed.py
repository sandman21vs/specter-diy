"""A key that is loaded into memory, as the menus see it"""
from binascii import hexlify

from ui.bridge import live


class Seed:
    # called with the seed when its key has to be derived again
    on_change = None

    def __init__(self, label, mnemonic, fingerprint, is_backed_up=False):
        self.label = label
        self.mnemonic = mnemonic
        self.raw_fingerprint = fingerprint
        self.passphrase = None
        self._passphrase_active = False
        # passphrase that raw_fingerprint belongs to
        self.applied = ""
        self.is_backed_up = is_backed_up
        # synching of the default wallet is tracked per seed
        self.has_been_synched = False

    @property
    def passphrase_active(self):
        return self._passphrase_active

    @passphrase_active.setter
    def passphrase_active(self, value):
        self._passphrase_active = bool(value)
        if self.secret() != self.applied and Seed.on_change is not None:
            Seed.on_change(self)

    def secret(self):
        """The passphrase in use right now"""
        if self.passphrase and self._passphrase_active:
            return self.passphrase
        return ""

    def get_fingerprint(self):
        return hexlify(self.raw_fingerprint).decode()

    @staticmethod
    def get_fingerprints(seeds):
        """Return list of fingerprints for a list of seeds."""
        return [seed.get_fingerprint() for seed in seeds]

    def known_bip85_derivations(self, all_seeds):
        """The firmware does not keep track of where a key came from"""
        return []
