"""Every interface has to create keys the same way"""
import os
import re
from unittest import TestCase

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "src")


class NewKeyTest(TestCase):
    def test_only_the_firmware_creates_phrases(self):
        """
        The sources of randomness are collected in Specter.new_mnemonic(). A
        draft that makes a phrase on its own would skip them.
        """
        found = []
        for folder in ("ui", "ui_marco", "ui_schnuartz"):
            for path, _, files in os.walk(os.path.join(SRC, folder)):
                for name in files:
                    if not name.endswith(".py") or name == "assets_data.py":
                        continue
                    with open(os.path.join(path, name), encoding="utf-8") as f:
                        if re.search(r"gen_mnemonic|mnemonic_from_bytes|gui\.new_mnemonic", f.read()):
                            found.append(name)
        self.assertEqual(found, [])

    def test_bridge_uses_it(self):
        with open(os.path.join(SRC, "ui", "bridge", "specter.py")) as f:
            self.assertEqual(f.read().count("await self.new_mnemonic()"), 1)
        with open(os.path.join(SRC, "specter.py")) as f:
            source = f.read()
        self.assertEqual(source.count("gen_mnemonic, bip39.WORDLIST"), 1)
        body = source.split("async def new_mnemonic(self):")[1].split("    async def ")[0]
        self.assertTrue(
            body.index("entropy_photo") < body.index("entropy.collect")
            < body.index("gen_mnemonic"))
