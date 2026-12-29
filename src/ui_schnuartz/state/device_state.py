"""State of the device, as the menus see it.

Same interface as stubs/device_state.py in the draft, answered by the firmware.
"""
import time

import platform

from .storage import SDFiles

# looking for files on every redraw would be slow
_CACHE_MS = 1000


def _platform_name():
    if platform.simulator:
        return "Simulator"
    import os

    try:
        return os.uname().machine
    except Exception:
        return "Unknown"


class DeviceState:

    def __init__(self, specter):
        self.specter = specter
        # function that passes requests on to the firmware
        self.ask = None

        self.has_battery = False
        self.battery_pct = None
        self.is_charging = False
        self.is_locked = False

        self.loaded_seeds = []
        self.active_seed = None
        self.registered_wallets = []
        self.active_wallet = None
        self.storage = SDFiles(self)
        self.fw_version = platform.get_version()
        self.platform_name = _platform_name()
        self._cache = {}

    def _cached(self, name, fn):
        now = time.ticks_ms()
        if name in self._cache:
            then, value = self._cache[name]
            if time.ticks_diff(now, then) < _CACHE_MS:
                return value
        try:
            value = bool(fn())
        except Exception:
            value = False
        self._cache[name] = (now, value)
        return value

    def forget_cache(self):
        self._cache = {}

    # ── Interfaces ───────────────────────────────────────────────────
    def _host_enabled(self, name):
        host = self.specter.find_host(name)
        return host is not None and host.is_enabled

    def hasQR(self):
        return self.specter.find_host("QRHost") is not None
    def QR_enabled(self):
        return self._host_enabled("QRHost")
    def hasUSB(self):
        return self.specter.find_host("USBHost") is not None
    def USB_enabled(self):
        return self._host_enabled("USBHost")
    def hasSD(self):
        return self.specter.find_host("SDHost") is not None
    def SD_enabled(self):
        return self._host_enabled("SDHost")
    def SD_detected(self):
        return self.SD_enabled() and self._cached(
            "sd", lambda: platform.sdcard.is_present)
    def SD_hasSeed(self):
        # reading the card on every redraw is not an option, and a text file
        # with a recovery phrase can have any name
        return self.SD_detected()
    def Flash_hasSeed(self):
        return self._cached("flash", self.specter.has_key_on_flash)
    def hasSmartCard(self):
        return hasattr(self.specter.keystore, "applet")
    def SmartCard_enabled(self):
        return self.hasSmartCard()
    def SmartCard_detected(self):
        return self.hasSmartCard()
    def SmartCard_hasSeed(self):
        return self.hasSmartCard() and self.specter.keystore.is_key_saved

    def set_QR_enabled(self, enabled):
        self.ask("host_enabled", host="QRHost", enabled=bool(enabled))
    def set_USB_enabled(self, enabled):
        self.ask("host_enabled", host="USBHost", enabled=bool(enabled))
    def set_SD_enabled(self, enabled):
        self.ask("host_enabled", host="SDHost", enabled=bool(enabled))
    def set_SmartCard_enabled(self, enabled):
        self.ask("switch_the_smartcard_off")

    # ── Seed helpers ─────────────────────────────────────────────────
    def set_active_seed(self, seed):
        self.active_seed = seed
        if not self.seed_matches_wallet(seed, self.active_wallet):
            self.active_wallet = self.get_default_wallet()

    def remove_seed(self, seed):
        """Remove a seed from loaded seeds."""
        if seed in self.loaded_seeds:
            self.loaded_seeds.remove(seed)
            if self.active_seed is seed:
                self.set_active_seed(self.loaded_seeds[0] if self.loaded_seeds else None)
            self.ask("remove_seed", seed=seed)

    def wallets_for_seed(self, seed):
        """
        Return wallets to list with this seed: the ones it can sign for, the
        shared Default Wallet and the watch-only ones, which go with any seed.
        """
        if seed is None:
            return None
        fp = seed.get_fingerprint()
        return [wallet for wallet in self.registered_wallets
                if wallet.is_default_wallet()
                or fp in wallet.required_fingerprints
                or self.is_watch_only(wallet)
                # the signers do not tell, but it was imported with this key
                or (wallet.seed is seed and not self.seeds_for_wallet(wallet))]

    def seed_matches_wallet(self, seed, wallet):
        """Check if a seed's fingerprint is in the wallet's required signers."""
        if not seed or not wallet:
            return False
        return wallet in self.wallets_for_seed(seed)

    # ── Wallet helpers ───────────────────────────────────────────────
    def get_default_wallet(self):
        for wallet in self.registered_wallets:
            if wallet.is_default_wallet():
                return wallet

    def set_active_wallet(self, wallet):
        self.active_wallet = wallet

    def addresses(self, wallet, change, start, count):
        """[(index, address, was it given out before)] of the active key"""
        real = wallet.real
        if wallet.is_default_wallet():
            real = self.specter.defaults.get(self.active_seed)
        branch = 1 if change else 0
        if real is None or branch >= real.descriptor.num_branches:
            return []
        return [
            (i, real.get_address(i, self.specter.network, branch)[0],
             not change and i < real.unused_recv)
            for i in range(start, start + count)
        ]

    def remove_wallet(self, wallet):
        """Remove a wallet descriptor."""
        if wallet in self.registered_wallets:
            self.registered_wallets.remove(wallet)
            if self.active_wallet is wallet:
                self.active_wallet = self.get_default_wallet()
            self.ask("remove_wallet", wallet=wallet)

    def seeds_for_wallet(self, wallet):
        """Return seeds that match this wallet (including the shared Default Wallet)."""
        if wallet is None:
            return None
        if wallet.is_default_wallet():
            # Default wallet matches any seed
            return self.loaded_seeds
        
        fps = set(wallet.required_fingerprints)
        return [seed for seed in self.loaded_seeds
                if seed.get_fingerprint() in fps] 

    def is_watch_only(self, wallet):
        """None of the loaded keys can sign for this wallet"""
        return wallet.watch_only and not self.seeds_for_wallet(wallet)

    def signing_match_count(self, wallet):
        """Return (matched_count, required_count) for the given wallet."""
        if not wallet:
            return (0, 0)
        # Default wallet: 1-of-1 whenever any seed is loaded
        if wallet.is_default_wallet():
            return (1, 1) if self.loaded_seeds else (0, 1)

        if wallet.is_standard():
            loaded_fps = set(seed.get_fingerprint() for seed in self.loaded_seeds)
            signers = wallet.required_fingerprints
            matched = len(loaded_fps & set(signers))
            return (matched, len(signers))
        else:
            # For non-standard wallets, we can't analyze the descriptor, so just return dummy values
            return (1, 1) if self.loaded_seeds else (0, 1)
