"""A wallet of one of the loaded keys, as the menus see it"""

from micropython import const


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
        # anything but the default wallet came from another app
        self.has_been_synched = not default
        self.account = 0 if default else facts.get("account", 0)
        self.derivation_path = None if default else facts.get("path")

    @property
    def label(self):
        return self._label

    @label.setter
    def label(self, value):
        self._label = value
        if (not self.default and value != self.saved_label
                and Wallet.on_rename is not None):
            Wallet.on_rename(self)

    def get_signers(self):
        """Return signer fingerprints as a stable, immutable collection."""
        return tuple(sorted(self.required_fingerprints))

    def derivation_parent(self, all_wallets):
        """Parent discovery via derivation sub-paths.

        A candidate must have the same signer fingerprints, irrespective of
        their descriptor order. Of those candidates, return the wallet whose
        derivation path is the longest strict prefix of this wallet's path
        (segment-wise), or ``None``.
        """
        if not self.derivation_path:
            return None
        mine = self.derivation_path.split("/")
        mine_signers = self.get_signers()
        best = None
        best_len = 0
        for other in all_wallets:
            if other is self or not other.derivation_path:
                continue
            if other.get_signers() != mine_signers:
                continue
            theirs = other.derivation_path.split("/")
            if (len(theirs) < len(mine)
                    and len(theirs) > best_len
                    and mine[:len(theirs)] == theirs):
                best = other
                best_len = len(theirs)
        return best

    def is_standard(self):
        """Return whether this wallet uses a standard descriptor policy."""
        return not self.is_custom

    def is_default_wallet(self):
        """Check if this wallet is the default "Standard" wallet."""
        return self.default


class WalletType:
    SINGLE_SIG_DEFAULT = const(0)
    SINGLE_SIG = const(1)
    MULTISIG = const(2)
    CUSTOM = const(3)

def _wallet_type_rank(wallet):
    """Return (type_rank, n, m, account) for sort ordering."""
    if wallet.isMultiSig:
        type_rank = WalletType.MULTISIG  # multisig
    elif wallet.is_default_wallet():
        type_rank = WalletType.SINGLE_SIG_DEFAULT  # single-sig default wallet
    elif wallet.is_standard():
        type_rank = WalletType.SINGLE_SIG  # non default singleSig
    else:
        type_rank = WalletType.CUSTOM  # custom / miniscript
    n = len(wallet.get_signers()) if wallet.isMultiSig else 0
    m = wallet.threshold if wallet.isMultiSig else 0
    return (type_rank, n, m, getattr(wallet, "account", 0))

_NETWORK_INFO = {
    "mainnet": (0, "main"),
    "testnet": (1, "test"),
    "signet":  (2, "sig"),
    "regtest": (3, "reg"),
}

def wallet_network_rank(network):
    """Return the stable display-order rank for a network name."""
    return _NETWORK_INFO.get(network, (len(_NETWORK_INFO), None))[0]

def wallet_network_text(network):
    """Return the short display text for a network name."""
    return _NETWORK_INFO.get(network, (None, None))[1]


def _wallet_policy_rank(wallet):
    if wallet.is_default_wallet():
        return 0
    elif wallet.is_standard():
        return 1
    else:
        return 2

def wallet_sort_key(wallet):
    """Return the canonical ordering key for wallet presentation."""
    signers = wallet.get_signers()

    return (
        len(signers),
        signers,
        wallet.threshold if wallet.isMultiSig else 1,
        _wallet_policy_rank(wallet),
        getattr(wallet, "account", 0),
        wallet_network_rank(wallet.net),
        str(wallet.label).lower(),
    )
