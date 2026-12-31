import sys

if sys.implementation.name != 'micropython':
    from native_support import setup_native_stubs

    setup_native_stubs()

from unittest import TestCase
from unittest.mock import patch
from io import BytesIO
import asyncio
import re

from tests.util import get_keystore, get_wallets_app, clear_testdir
from apps.wallets import manager as manager_module
from apps.wallets.manager import VERIFY_ADDRESS, WalletError
from embit.liquid.addresses import to_unconfidential, address as liquid_address, addr_decode
from embit import ec

from .test_wallet_manager_parsing import DOC_NAMED_DESCRIPTOR


class Shown:
    """Stands for a screen, keeps what it was made with"""

    def __init__(self, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs


class WalletScreenStub(Shown):
    pass


class PromptStub(Shown):
    pass


class AddressSearchTest(TestCase):
    network = "regtest"

    def setUp(self):
        clear_testdir()
        self.addCleanup(clear_testdir)
        for name, stub in (("WalletScreen", WalletScreenStub), ("Prompt", PromptStub)):
            p = patch.object(manager_module, name, stub)
            p.start()
            self.addCleanup(p.stop)
        self.load(self.network)

    def load(self, network):
        self.manager = get_wallets_app(get_keystore(), network).manager
        self.wallet = self.manager.wallets[0]

    def scan(self, data, answers=()):
        """Returns the result and the screens that were shown"""
        screens = []
        answers = list(answers)

        async def show_screen(scr):
            screens.append(scr)
            return answers.pop(0) if isinstance(scr, PromptStub) else None

        if isinstance(data, str):
            data = data.encode()
        self.assertTrue(self.manager.can_process(BytesIO(data)), data)
        res = asyncio.run(self.manager.process_host_command(BytesIO(data), show_screen))
        return res, screens

    def address(self, idx, branch=0, wallet=None):
        return (wallet or self.wallet).get_address(idx, self.manager.network, branch)[0]

    def assertShows(self, screens, wallet, idx, branch=0):
        self.assertIsInstance(screens[-1], WalletScreenStub)
        self.assertIs(screens[-1].args[0], wallet)
        self.assertEqual(screens[-1].args[2], idx)
        self.assertEqual(screens[-1].kwargs, {"branch_index": branch})

    def test_all_forms_of_a_plain_address(self):
        addr = self.address(7)
        for data in (
            addr,
            addr.upper(),
            addr + "\n",
            "bitcoin:" + addr,
            "BITCOIN:" + addr.upper(),
            "bitcoin:%s?amount=0.001&label=rent" % addr,
        ):
            with self.subTest(data=data):
                res, screens = self.scan(data)
                self.assertTrue(res)
                self.assertEqual(len(screens), 1)
                self.assertShows(screens, self.wallet, 7)

    def test_index_still_works(self):
        res, screens = self.scan("bitcoin:%s?index=250" % self.address(250))
        self.assertShows(screens, self.wallet, 250)
        with self.assertRaisesRegex(WalletError, "Can't find wallet"):
            self.scan("bitcoin:%s?index=3" % self.address(250))

    def test_change_address(self):
        _, screens = self.scan(self.address(99, 1))
        self.assertShows(screens, self.wallet, 99, 1)

    def test_other_wallet(self):
        desc = re.sub(r"(tpub\w+)", r"\1/{0,1}/*", DOC_NAMED_DESCRIPTOR)
        multisig = self.manager.parse_wallet(desc)
        self.manager.add_wallet(multisig)
        _, screens = self.scan(self.address(5, 1, wallet=multisig))
        self.assertShows(screens, multisig, 5, 1)

    def test_wallet_with_a_single_address(self):
        single = self.manager.parse_wallet(DOC_NAMED_DESCRIPTOR)
        self.manager.add_wallet(single)
        _, screens = self.scan(self.address(0, wallet=single))
        self.assertShows(screens, single, 0)

    def test_asks_before_it_goes_on(self):
        res, screens = self.scan(self.address(150), [True])
        self.assertTrue(res)
        self.assertEqual(len(screens), 2)
        self.assertIn("first 100", screens[0].args[1])
        self.assertShows(screens, self.wallet, 150)
        res, screens = self.scan(self.address(250), [True, False])
        self.assertFalse(res)
        self.assertIn("first 200", screens[-1].args[1])
        self.assertIsInstance(screens[-1], PromptStub)

    def test_covers_the_known_gap(self):
        self.wallet.gaps = [180, 20]
        _, screens = self.scan(self.address(179))
        self.assertShows(screens, self.wallet, 179)

    def test_address_of_someone_else(self):
        other = get_wallets_app(get_keystore("abandon " * 11 + "about"), "regtest").manager
        addr = other.wallets[0].get_address(0, "regtest")[0]
        res, screens = self.scan(addr, [False])
        self.assertFalse(res)
        self.assertIsInstance(screens[0], PromptStub)

    def test_other_network_and_type(self):
        # the same key on another network has the same script
        main = self.wallet.descriptor.derive(0, branch_index=0).script_pubkey()
        addr = main.address(self.manager.Networks["main"])
        with self.assertRaisesRegex(WalletError, "not from the"):
            self.scan(addr)
        with self.assertRaisesRegex(WalletError, "this type"):
            self.scan("2N3oefVeg6stiTb5Kh3ozCSkaqmx91FDbsm")

    def test_broken_address(self):
        addr = self.address(0)
        broken = addr[:-1] + ("q" if addr[-1] != "q" else "p")
        self.assertFalse(self.manager.can_process(BytesIO(broken.encode())))
        with self.assertRaisesRegex(WalletError, "Invalid address"):
            self.scan("bitcoin:" + broken)

    def test_other_data_is_not_an_address(self):
        for data in (
            b"",
            b"hello",
            b"ability " * 11 + b"acid",
            b"1" * 48,
            b"\x00\xff" * 16,
            # private key and xpub, base58 as well
            b"KwDiBf89QgGbjEhKnhXJuH7LrciVrZi3qYjgd9M7rFU73sVHnoWn",
            b"xpub661MyMwAqRbcFtXgS5sYJABqqG9YLmC4Q1Rdap9gSE8NqtwybGhePY2gZ29ESFjqJoCu1Rupje8YtGqsefD265TMg7usUDFdp6W1EGMcet8",
            self.address(0).encode() + b" and more",
        ):
            with self.subTest(data=data):
                self.assertFalse(self.manager.can_process(BytesIO(data)))


class LiquidAddressSearchTest(AddressSearchTest):
    network = "elementsregtest"

    # these need Bitcoin wallets
    test_other_wallet = None
    test_wallet_with_a_single_address = None
    test_other_network_and_type = None
    test_address_of_someone_else = None

    def test_confidential_and_unconfidential(self):
        addr = self.address(7)
        self.assertNotEqual(addr, to_unconfidential(addr))
        for a in (addr, to_unconfidential(addr)):
            _, screens = self.scan(a)
            self.assertShows(screens, self.wallet, 7)

    def test_wrong_blinding_key(self):
        sc, _ = addr_decode(self.address(7))
        pub = ec.PrivateKey(b"\x11" * 32).get_public_key()
        addr = liquid_address(sc, pub, self.manager.Networks[self.network])
        res, screens = self.scan(addr, [False])
        self.assertFalse(res)
        self.assertIsInstance(screens[0], PromptStub)
