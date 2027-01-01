"""
What the screen shows has to be what gets signed.

A version 0 PSBT has the transaction in its global section. The fields that
repeat a part of it in the input and output sections (amount, address, txid,
index, sequence) only exist in version 2. If a version 0 file carries them
anyway, they must not reach the screen: the signature is for the global
transaction.
"""
import sys

if sys.implementation.name != 'micropython':
    from native_support import setup_native_stubs

    setup_native_stubs()

import asyncio
from io import BytesIO
from unittest import TestCase

from embit.descriptor import Descriptor
from embit.ec import Signature
from embit.networks import NETWORKS
from embit.psbt import PSBT, DerivationPath, PSBTError
from embit.script import Script
from embit.transaction import SIGHASH, Transaction, TransactionInput, TransactionOutput

from apps.wallets.liquid.manager import LWalletManager
from apps.wallets.manager import RAW_STREAM, WalletError
from tests.util import get_keystore, get_wallets_app, clear_testdir

H = 0x80000000
REAL = Script(b"\x00\x14" + b"\x66" * 20)
OTHER = Script(b"\x00\x14" + b"\x11" * 20)


class ShownIsSignedTest(TestCase):
    def setUp(self):
        clear_testdir()
        self.keystore = get_keystore()
        self.manager = get_wallets_app(self.keystore, "regtest").manager
        wallet = Descriptor.from_string(str(self.manager.wallets[0].descriptor))
        self.key = wallet.derive(0, branch_index=0)
        self.change = wallet.derive(0, branch_index=1)

    def tearDown(self):
        clear_testdir()

    def psbt(self, version=None):
        prev = Transaction(
            vin=[TransactionInput(b"\x42" * 32, 0)],
            vout=[TransactionOutput(100_000, self.key.script_pubkey())],
        )
        psbt = PSBT(Transaction(
            vin=[TransactionInput(prev.txid(), 0, sequence=0xFFFFFFFD)],
            vout=[TransactionOutput(90_000, REAL)],
        ), version=version)
        inp = psbt.inputs[0]
        inp.witness_utxo = prev.vout[0]
        inp.bip32_derivations[self.key.keys[0].get_public_key()] = DerivationPath(
            self.keystore.fingerprint, [H + 84, H + 1, H, 0, 0]
        )
        return psbt

    def sign(self, psbt):
        """Returns what the last screen shows and the signed transaction"""
        metas = []

        async def confirm(wallets, meta, show_screen):
            metas.append(meta)
            return {"sighash": None}

        self.manager.confirm_transaction = confirm
        fname = asyncio.run(self.manager.sign_psbt(
            BytesIO(psbt if isinstance(psbt, bytes) else psbt.serialize()), None, encoding=RAW_STREAM
        ))
        with open(fname, "rb") as f:
            return metas[0], PSBT.parse(f.read())

    def digest(self, tx):
        code = Script(b"\x76\xa9" + self.key.script_pubkey().data[1:] + b"\x88\xac")
        return tx.sighash_segwit(0, code, 100_000, SIGHASH.ALL)

    def assert_refused(self, psbt):
        with self.assertRaises(WalletError):
            meta, signed = self.sign(psbt)
            (pub, sig), = signed.inputs[0].partial_sigs.items()
            real = pub.verify(Signature.parse(sig[:-1]), self.digest(signed.tx))
            print("\nshown %s, signed %s: %s" % (
                meta["outputs"][0], signed.tx.vout[0].script_pubkey, real))

    def test_normal_transactions_work(self):
        for version in (None, 2):
            meta, signed = self.sign(self.psbt(version))
            (pub, sig), = signed.inputs[0].partial_sigs.items()
            self.assertTrue(
                pub.verify(Signature.parse(sig[:-1]), self.digest(signed.tx)))
            shown = meta["outputs"][0]
            self.assertEqual(shown["value"], 90_000)
            self.assertEqual(shown["address"], REAL.address(NETWORKS["regtest"]))
            self.assertEqual(signed.tx.vout[0].script_pubkey, REAL)

    def test_other_address_in_the_output(self):
        psbt = self.psbt()
        psbt.outputs[0].unknown = {b"\x04": OTHER.data}
        self.assert_refused(psbt)

    def test_other_amount_in_the_output(self):
        psbt = self.psbt()
        psbt.outputs[0].unknown = {b"\x03": (10).to_bytes(8, "little")}
        self.assert_refused(psbt)

    def test_output_disguised_as_change(self):
        """The worst one: change is not even on the first page"""
        psbt = self.psbt()
        out = psbt.outputs[0]
        out.unknown = {b"\x04": self.change.script_pubkey().data}
        out.bip32_derivations[self.change.keys[0].get_public_key()] = DerivationPath(
            self.keystore.fingerprint, [H + 84, H + 1, H, 1, 0]
        )
        self.assert_refused(psbt)

    def test_other_fields_in_the_input(self):
        for key, value in ((b"\x0e", b"\x55" * 32), (b"\x0f", b"\x01\0\0\0"),
                           (b"\x10", b"\xff" * 4)):
            with self.subTest(key=key):
                psbt = self.psbt()
                psbt.inputs[0].unknown = {key: value}
                self.assert_refused(psbt)

    def test_version_2_fields_twice(self):
        for key in (b"\x04\x00", b"\x03\x00"):
            with self.subTest(key=key):
                psbt = self.psbt(version=2)
                psbt.outputs[0].unknown = {key: OTHER.data}
                self.assert_refused(psbt)
        raw = self.psbt(version=2).serialize()
        field = b"\x01\x04\x16" + REAL.data
        self.assertEqual(raw.count(field), 1)
        raw = raw.replace(field, field + b"\x01\x04\x16" + OTHER.data)
        with self.assertRaises(WalletError):
            self.sign(raw)

    def test_other_global_fields(self):
        raw = self.psbt().serialize()
        end = raw.index(b"\x00\x01\x01\x1f")  # separator, then the utxo
        for extra in (b"\x01\x05\x01\x01", b"\x01\xfb\x04\x02\0\0\0"):
            with self.subTest(extra=extra):
                with self.assertRaises(WalletError):
                    self.sign(raw[:end] + extra + raw[end:])

    def test_liquid_uses_the_same_check(self):
        """There the asset can be replaced as well"""
        manager = LWalletManager.__new__(LWalletManager)
        for key in (b"\x03", b"\x04", b"\xfc\x04pset\x02"):
            scope = bytes([len(key)]) + key + b"\x01\x01\x00"
            with self.assertRaises(PSBTError):
                manager.check_scope_fields(BytesIO(scope), 0, manager.OUTPUT_TX_FIELDS)
            manager.check_scope_fields(BytesIO(scope), 2, manager.OUTPUT_TX_FIELDS)


if __name__ == "__main__":
    import unittest
    unittest.main()
