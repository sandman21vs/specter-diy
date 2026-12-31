"""Live data behind the seed and wallet objects of a draft.

The drafts read plain attributes from their Seed and Wallet objects. The
functions below produce those values from the keystore and the wallets app.
"""
from binascii import hexlify
from embit import bip32, bip39

NETWORK_NAMES = {
    "main": "mainnet",
    "test": "testnet",
}


def fingerprint(mnemonic, passphrase=""):
    """Master fingerprint as raw bytes"""
    root = bip32.HDKey.from_seed(bip39.mnemonic_to_seed(mnemonic, passphrase))
    return root.child(0).fingerprint


def network_name(network):
    return NETWORK_NAMES.get(network, network)


def is_stored_default(wallet):
    """The wallet every key gets when it is loaded for the first time"""
    return wallet.path is not None and wallet.path.rstrip("/").endswith("/0")


def wallet_facts(wallet):
    """What the drafts want to know about a wallet"""
    descriptor = wallet.descriptor
    signers = []
    accounts = []
    for key in descriptor.keys:
        if key.fingerprint is not None:
            signers.append(hexlify(key.fingerprint).decode())
        if key.origin is None:
            continue
        path = key.origin.derivation
        if len(path) > 2:
            accounts.append(path[2] & 0x7FFFFFFF)
    multisig = bool(descriptor.is_basic_multisig)
    threshold = None
    if multisig:
        threshold = descriptor.miniscript.args[0].num
    path = None
    for key in descriptor.keys:
        if key.origin is not None:
            path = bip32.path_to_str(key.origin.derivation).replace("h", "'")
            break
    return {
        "descriptor": str(descriptor),
        "signers": signers,
        "multisig": multisig,
        "threshold": threshold,
        "account": accounts[0] if accounts and min(accounts) == max(accounts) else 0,
        "custom": bool(wallet.is_complex),
        "watch_only": bool(wallet.is_watchonly),
        "path": path,
    }


def has_address(wallet, target, count):
    """Checks the first addresses of every branch for this script"""
    if wallet.get_descriptor(0)[0].script_pubkey().script_type() != target.script_type():
        return False
    if not wallet.descriptor.is_wildcard:
        count = 1
    for branch in range(wallet.descriptor.num_branches):
        for index in range(count):
            if wallet.script_pubkey((branch, index))[0] == target:
                return True
    return False


def find_signers(stream, fingerprints, chunk=512):
    """
    Returns the indexes of the fingerprints that are mentioned in the data.

    Only used to decide which of the loaded keys should look at a request. The
    request itself is still fully checked by the app that processes it. Data can
    be binary, base64 (transactions) or text (descriptors).
    """
    from binascii import a2b_base64

    raw = [bytes(f) for f in fingerprints]
    text = [hexlify(f) for f in raw]
    found = set()

    def look(data):
        for i in range(len(raw)):
            if raw[i] in data or text[i] in data.lower():
                found.add(i)

    stream.seek(0)
    head = stream.read(16)
    # an optional "sign " command goes before the transaction
    start = 5 if head.startswith(b"sign ") else 0
    b64 = head[start:].startswith(b"cHNi") or head[start:].startswith(b"cHNl")
    stream.seek(start)
    tail = b""
    while True:
        block = stream.read(chunk)
        if not block:
            break
        if b64:
            # chunk is a multiple of 4, so every block decodes on its own
            try:
                block = a2b_base64(block.strip())
            except Exception:
                break
        look(tail + block)
        tail = (tail + block)[-8:]
    stream.seek(0)
    return found
