"""Files on the SD card, sorted the way the SD card screen shows them.

Same names and texts as storage.py in the draft. Only looks at the files:
loading, saving and signing is done by the firmware.
"""
import json
import os

import platform
from embit import bip39

# enough to tell what is in a file
_HEAD = 2048

_DESCRIPTORS = ("pkh(", "wpkh(", "sh(", "wsh(", "tr(")


def _mnemonic(text):
    mnemonic = " ".join(text.split())
    if len(mnemonic.split()) not in (12, 15, 18, 21, 24):
        return None
    try:
        return mnemonic if bip39.mnemonic_is_valid(mnemonic) else None
    except Exception:
        return None


def parse_wallet(text):
    """Returns (label, descriptor) or None"""
    text = text.strip()
    if text.startswith("{"):
        try:
            data = json.loads(text)
            label, text = data.get("label"), data["descriptor"].strip()
        except Exception:
            return None
        return label, text
    label = None
    if "&" in text:
        parts = text.split("&")
        label, text = "&".join(parts[:-1]), parts[-1]
        if label.startswith("addwallet "):
            label = label[10:]
    return (label, text) if text.startswith(_DESCRIPTORS) else None


def display_name(filename):
    name = filename.rsplit(".", 1)[0].replace("_", " ").replace("-", " ")
    parts = name.split()
    if parts and parts[0].isdigit():
        parts = parts[1:]
    return " ".join(parts) or filename


class SDFiles:
    SD_SEED = "seed"
    SD_TRANSACTION = "transaction"
    SD_WALLET = "wallet"
    SD_OTHER = "other"

    def __init__(self, state):
        self.state = state

    @property
    def keystore(self):
        return self.state.specter.keystore

    @property
    def sd_root(self):
        return platform.fpath("/sd")

    @property
    def sd_prefix(self):
        """Files with keys that this device saved, None if it can't"""
        if not hasattr(self.keystore, "sdpath"):
            return None
        return self.keystore.fileprefix(self.keystore.sdpath)

    def sd_present(self):
        return self.state.SD_detected()

    def list_sd_entries(self):
        if not self.sd_present():
            return []
        entries = []
        known = [seed.mnemonic for seed in self.state.loaded_seeds]
        prefix = self.sd_prefix
        try:
            with platform.sdcard:
                files = [f for f in os.ilistdir(self.sd_root)
                         if f[1] == 0x8000 and not f[0].startswith(".")]
                for f in sorted(files):
                    entries.append(self._classify(f[0], prefix, known))
        except OSError as e:
            print("SD card:", e)
        return entries

    def _classify(self, name, prefix, known):
        path = self.sd_root + "/" + name
        entry = {
            "name": name, "size": os.stat(path)[6], "kind": self.SD_OTHER,
            "label": display_name(name), "detail": "Other file",
        }
        if prefix is not None and name.startswith(prefix):
            entry.update({
                "kind": self.SD_SEED, "encrypted": True, "imported": False,
                "label": display_name(name[len(prefix) + 1:] or "Default"),
                "detail": "Encrypted seed phrase",
            })
            try:
                _, data = self.keystore.load_aead(path, self.keystore.enc_secret)
                entry["imported"] = data.decode() in known
            except Exception:
                entry["detail"] = "Damaged seed phrase"
            return entry
        with open(path, "rb") as f:
            data = f.read(_HEAD)
        if (data.startswith(b"psbt\xff") or data.startswith(b"cHNidP")
                or name.lower().endswith(".psbt")):
            entry.update({"kind": self.SD_TRANSACTION, "detail": "Bitcoin transaction | PSBT"})
            return entry
        try:
            text = data.decode()
        except Exception:
            return entry
        mnemonic = _mnemonic(text)
        if mnemonic:
            entry.update({
                "kind": self.SD_SEED, "encrypted": False, "imported": mnemonic in known,
                "detail": "Seed phrase | %d words" % len(mnemonic.split()),
            })
        elif parse_wallet(text) or (text.startswith("{") and '"descriptor"' in text):
            entry.update({"kind": self.SD_WALLET, "detail": "Wallet descriptor"})
        return entry

    def read_wallet(self, name):
        """Whole file: (label, descriptor) or None"""
        with platform.sdcard:
            with open(self.sd_root + "/" + name, "rb") as f:
                text = f.read().decode()
        return parse_wallet(text)
