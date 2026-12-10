"""
Backup app - can load secrets from a text file or qr code that starts with
bip39: <recovery phrase>
"""
from app import BaseApp, AppError
from embit import bip39
from gui.screens import Prompt
from gui.components.mnemonic import MnemonicTable
from io import BytesIO
import lvgl as lv

# Should be called App if you use a single file
class App(BaseApp):
    """Allows to load mnemonic from text file / QR code"""
    name = "backup"
    prefixes = [b"bip39:"]

    async def process_host_command(self, stream, show_fn):
        # reads prefix from the stream (until first space)
        prefix = self.get_prefix(stream)
        if prefix not in self.prefixes:
            # WTF? It's not our data...
            raise AppError("Prefix is not valid: %s" % prefix.decode())
        mnemonic = stream.read().strip().decode()
        if not bip39.mnemonic_is_valid(mnemonic):
            raise AppError("Invalid mnemonic!")
        scr = Prompt("Load this mnemonic to memory?", "Mnemonic:")
        table = MnemonicTable(scr)
        table.align_to(scr.message, lv.ALIGN.OUT_BOTTOM_MID, 0, 30)
        table.set_mnemonic(mnemonic)
        confirm = await show_fn(scr)
        if confirm:
            # Route through the root set_mnemonic flow (Specter.set_mnemonic,
            # like apps/bip85.py): it calls keystore.set_mnemonic AND
            # init_apps(), so the apps (wallets) re-initialize under the new
            # key's fingerprint dir. A direct keystore.set_mnemonic here would
            # leave them under the old key's dir.
            await self.communicate(
                BytesIO(b"set_mnemonic " + mnemonic.encode()), app="",
            )
        return confirm
