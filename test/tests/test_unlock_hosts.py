import asyncio
from unittest import TestCase

from specter import Specter


class TestUnlockReenablesHosts(TestCase):
    """lock() disables every host, but unlock() must re-enable them all.

    Reduced from SOURCE's TestAutoLockReenable (Tab5 auto_lock feature does
    not exist here): drive a lock()/unlock() cycle directly with fake
    hosts + keystore and assert host.enable() runs in the unlock flow.
    Without the fix a button host (QR/SD-style) stays disabled after
    unlock and its update_loop stops pumping.
    """

    def test_unlock_reenables_all_hosts(self):
        calls = []

        class FakeGui:
            background = None

        class FakeKeystore:
            is_pin_set = True
            is_locked = False
            settings_key = b"key"

            def lock(self):
                self.is_locked = True

            async def unlock(self):
                self.is_locked = False

            def load_aead(self, path, key):
                return (b"{}", b"")

        class FakeHost:
            in_progress = False
            enabled = True
            # a button host: mainmenu() only re-enables buttonless hosts,
            # so this is exactly the QR/SD-style host the bug strands
            button = 1

            async def disable(self):
                self.enabled = False
                calls.append("disable")

            async def enable(self):
                self.enabled = True
                calls.append("enable")

            def load_settings(self, keystore):
                calls.append("host_load_settings")

        host = FakeHost()
        specter = Specter(
            gui=FakeGui(),
            keystores=[],
            hosts=[host],
            apps=[],
            settings_path="testdir/unlock_hosts",
        )
        specter.keystore = FakeKeystore()
        # keep load_settings() off the filesystem error path
        specter.SETTINGS_DIR = "testdir/unlock_hosts"

        asyncio.run(specter.lock())
        self.assertFalse(host.enabled)
        self.assertIn("disable", calls)

        asyncio.run(specter.unlock())
        # the host must be re-enabled, else its update_loop stops pumping
        self.assertTrue(host.enabled)
        # and after its settings were (re)loaded
        self.assertIn("enable", calls)
        self.assertTrue(calls.index("host_load_settings") < calls.index("enable"))