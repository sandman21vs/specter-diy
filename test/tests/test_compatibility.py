from unittest import TestCase
from apps.compatibility import App, parse_software_wallet_json, parse_cc_wallet_txt
from apps.wallets.manager import WalletManager
import json
from io import BytesIO

WALLET_SOFTWARE = b'{"label": "blah", "blockheight": 0, "descriptor": "wsh(sortedmulti(1,[fb7c1f11/48h/1h/0h/2h]tpubDExnGppazLhZPNadP8Q5Vgee2QcvbyAf9GvGaEY7ALVJREaG2vdTqv1MHRoDtPaYP3y1DGVx7wrKKhsLhs26GY263uE6Wi3qNbi71AHZ6p7/0/*,[33a2bf0c/48h/1h/0h/2h]tpubDF4cAhFDn6XSPhQtFECSkQm35oEzVyHHAiPa4Qy83fBtPw9nFJAodN6xF6nY7y2xKMGc5nbDFZfAac88oaurVzrCUxyhmc9J8W5tg3N5NkS/0/*))#vk844svv", "devices": [{"type": "specter", "label": "ability"}, {"type": "coldcard", "label": "hox"}]}'

COLDCARD_FILE = """
# Coldcard Multisig setup file (created on Specter Desktop)
#
Name: blah
Policy: 1 of 2
Derivation: m/48'/1'/0'/2'
Format: P2WSH
FB7C1F11: tpubDExnGppazLhZPNadP8Q5Vgee2QcvbyAf9GvGaEY7ALVJREaG2vdTqv1MHRoDtPaYP3y1DGVx7wrKKhsLhs26GY263uE6Wi3qNbi71AHZ6p7
33A2BF0C: tpubDF4cAhFDn6XSPhQtFECSkQm35oEzVyHHAiPa4Qy83fBtPw9nFJAodN6xF6nY7y2xKMGc5nbDFZfAac88oaurVzrCUxyhmc9J8W5tg3N5NkS
"""

EXPECTED = ('blah', 'wsh(sortedmulti(1,[fb7c1f11/48h/1h/0h/2h]tpubDExnGppazLhZPNadP8Q5Vgee2QcvbyAf9GvGaEY7ALVJREaG2vdTqv1MHRoDtPaYP3y1DGVx7wrKKhsLhs26GY263uE6Wi3qNbi71AHZ6p7/{0,1}/*,[33a2bf0c/48h/1h/0h/2h]tpubDF4cAhFDn6XSPhQtFECSkQm35oEzVyHHAiPa4Qy83fBtPw9nFJAodN6xF6nY7y2xKMGc5nbDFZfAac88oaurVzrCUxyhmc9J8W5tg3N5NkS/{0,1}/*))')

class CompatibilityTest(TestCase):

    def test_import(self):
        self.assertEqual(EXPECTED, parse_software_wallet_json(json.load(BytesIO(WALLET_SOFTWARE))))
        self.assertEqual(EXPECTED, parse_cc_wallet_txt(BytesIO(COLDCARD_FILE.encode())))


class _Wallets(WalletManager):
    def __init__(self):
        pass


class JSONRoutingTest(TestCase):
    """Exactly one app must claim a wallet json, or the device can't pick one"""

    def claimed_by(self, data):
        compatibility = App.can_process(None, BytesIO(data))
        wallets = _Wallets().can_process(BytesIO(data))
        return compatibility, wallets

    def test_compact_json(self):
        # without spaces the descriptor starts within the first 40 bytes
        desc = json.load(BytesIO(WALLET_SOFTWARE))["descriptor"]
        for start in ('{"descriptor":"%s","label":"blah"}', '{"label":"blah","descriptor":"%s"}'):
            data = (start % desc).encode()
            self.assertEqual(self.claimed_by(data), (True, False))
            self.assertEqual(EXPECTED, parse_software_wallet_json(json.load(BytesIO(data))))

    def test_json_with_spaces(self):
        self.assertEqual(self.claimed_by(WALLET_SOFTWARE), (True, False))

    def test_ampersand_in_label(self):
        self.assertEqual(self.claimed_by(b'{"label":"Alice&Bob","descriptor":"wsh()"}'), (True, False))

    def test_descriptor_still_goes_to_wallets(self):
        desc = EXPECTED[1].encode()
        self.assertEqual(self.claimed_by(desc), (False, True))
        self.assertEqual(self.claimed_by(b"blah&" + desc), (False, True))
        self.assertEqual(self.claimed_by(b"addwallet blah&" + desc), (False, True))
