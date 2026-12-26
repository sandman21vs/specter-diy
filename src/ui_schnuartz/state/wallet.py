"""A wallet of one of the loaded keys, as the screens see it"""

ADDR_NATIVE_SEGWIT = "native_segwit"
ADDR_NESTED_SEGWIT = "nested_segwit"
ADDR_LEGACY = "legacy"
ADDR_TAPROOT = "taproot"


def _address_type(descriptor):
    if descriptor.startswith("tr("):
        return ADDR_TAPROOT
    if descriptor.startswith("sh(w"):
        return ADDR_NESTED_SEGWIT
    if descriptor.startswith("sh(") or descriptor.startswith("pkh("):
        return ADDR_LEGACY
    return ADDR_NATIVE_SEGWIT


class Wallet:
    # called with the wallet when the user gave it another name
    on_rename = None

    def __init__(self, facts, real, seed, net, default):
        # there is one "Default" entry for all keys, see BridgeSpecter
        self.default = default
        self.real = real
        self.seed = seed
        self.key = facts.get("descriptor")
        self.descriptor = "default" if default else self.key
        self.saved_label = "Default" if default else real.name
        self._label = self.saved_label
        self.isMultiSig = not default and facts.get("multisig", False)
        self.is_custom = not default and facts.get("custom", False)
        # the key it was imported with can not sign for it
        self.watch_only = not default and facts.get("watch_only", False)
        self.net = net
        self.threshold = facts.get("threshold")
        self.required_fingerprints = [] if default else facts.get("signers", [])
        self.address_type = _address_type(self.key or "")
        self.account = 0 if default else facts.get("account", 0)
        # names of the companion apps, until the device is switched off
        self.shared_with = []
        self.has_been_synched = False

    @property
    def has_been_exported(self):
        return self.has_been_synched

    @property
    def label(self):
        return self._label

    @label.setter
    def label(self, value):
        if self.default:
            return
        self._label = value
        if value != self.saved_label and Wallet.on_rename is not None:
            Wallet.on_rename(self)

    def is_standard(self):
        """Return whether this wallet uses a standard descriptor policy."""
        return not self.is_custom

    def is_default_wallet(self):
        return self.default

    def mark_shared(self, app_name):
        self.has_been_synched = True
        if app_name not in self.shared_with:
            self.shared_with.append(app_name)
