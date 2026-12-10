"""Widget-level layout geometry regression tests (LVGL real geometry).

Ported from SOURCE (tab5-esp tab5/tests/test_layout.py:68-198): the
"fixed-y under a variable-height title/note" hazard -- every widget anchored
below the title must stay clear of a multi-line note or a wrapped
(user-controlled) title. The unix harness runs real LVGL (commit 428335e inits
the display before the tests package imports), so actual geometry is asserted
at 480x800.

This file is the widget-level complement to test_layout_seam.py, which pins
the board-aware HOR_RES/VER_RES *expressions* at the 480x800 anchor; this file
asserts the *laid-out* geometry. test_layout_seam.py is not modified.

PORTED (14 tests, green on TARGET):
  TestPromptLayout          x2  (page below note / below title)
  TestMnemonicPromptLayout  x2  (table below note / title+50 without note)
  TestMnemonicScreenLayout  x1  (table below a multi-line note)
  TestMenuLayout            x2  (short-title page position / wrapped-title push)
  TestInputScreensLayout    x4  (ta y == 170; ta below a long note)
  TestDevSettingsLayout     x1  (usb_switch below a long note)
  TestWalletScreensLayout   x2  (policy below a wrapped title; note chained)

The six mnemonic/menu/wallet tests were previously blocked by TARGET gaps
(recorded in the 2026-11 port notes): TARGET lacked the five SOURCE overlap
fixes they target. Those fixes are now ported -- MnemonicPrompt/MnemonicScreen
keep self.table/self.note and anchor the table below the note, Menu pushes the
page below a wrapped title, and the wallet screens anchor the policy (and the
WalletScreen note) below the title -- mirroring SOURCE commit b747e3bb9
(tab5-esp "fix(tab5): anchor content below notes to prevent overlaps").
"""

import gc
import unittest

import display
import lvgl as lv

import embit.bip39 as bip39


def _init_styles():
    from gui.common import init_styles
    from gui.components import styles

    # init_styles() replaces module-level style wrappers; calling it again
    # while an earlier screen is alive dangles their raw pointers. Skip when
    # styles already exist.
    if "theme" not in styles:
        init_styles()


def _pump(ticks=2):
    for _ in range(ticks):
        display.update(30)


def _bottom(obj):
    return obj.get_y() + obj.get_height()


def _mnemonic():
    return bip39.mnemonic_from_bytes(b"\x01" * 16)


class _LayoutTestBase(unittest.TestCase):
    def setUp(self):
        gc.collect()
        _init_styles()
        self._screens = []

    def tearDown(self):
        # Mirror gui/core.load_screen: it always loads the replacement before
        # deleting the old screen. Deleting the ACTIVE screen without a
        # replacement leaves the active-screen pointer dangling; the next LVGL
        # tick then dereferences it. This binding exposes delete_async() on the
        # object (no display.del_async).
        lv.screen_load(lv.obj())
        for scr in self._screens:
            scr.delete_async()
        self._screens = []
        gc.collect()
        _pump()

    def show(self, scr):
        self._screens.append(scr)
        lv.screen_load(scr)
        _pump()
        return scr


class TestPromptLayout(_LayoutTestBase):
    def test_page_below_multiline_note(self):
        from gui.screens.prompt import Prompt

        scr = self.show(
            Prompt("Are you sure?", "Make a choice", note="line one\nline two")
        )
        self.assertTrue(scr.page.get_y() >= _bottom(scr.note))

    def test_page_below_title_without_note(self):
        from gui.screens.prompt import Prompt

        scr = self.show(Prompt("Are you sure?", "Make a choice"))
        self.assertEqual(scr.page.get_y(), _bottom(scr.title))


class TestMnemonicPromptLayout(_LayoutTestBase):
    def test_table_below_warning_note(self):
        # The import-over-existing-key flow: a 4-line note with the REPLACE
        # warning must not be covered by the mnemonic table.
        from gui.screens.mnemonic import MnemonicPrompt

        note = (
            "Data looks like a standard mnemonic.\n"
            "Do you want to use it?\n\n"
            "WARNING: this will REPLACE your current wallet key."
        )
        scr = self.show(MnemonicPrompt(_mnemonic(), note=note))
        # LVGL9 defers the table's align_to resolution (pump alone leaves
        # get_y() at 0); force a layout pass before the read-back -- the same
        # pattern the ported ta tests use.
        scr.table.update_layout()
        _pump()
        self.assertTrue(scr.table.get_y() >= _bottom(scr.note))

    def test_table_position_without_note(self):
        from gui.screens.mnemonic import MnemonicPrompt

        scr = self.show(MnemonicPrompt(_mnemonic()))
        scr.table.update_layout()
        _pump()
        # unchanged layout: 50px below the title
        self.assertEqual(
            scr.table.get_y(), scr.title.get_y() + scr.title.get_height() + 50
        )


class TestMnemonicScreenLayout(_LayoutTestBase):
    def test_table_below_multiline_note(self):
        from gui.screens.mnemonic import NewMnemonicScreen

        def generator(n):
            return bip39.mnemonic_from_bytes(b"\x01" * (n * 4 // 3))

        scr = self.show(
            NewMnemonicScreen(
                generator, bip39.WORDLIST, lambda m: m, note="line one\nline two"
            )
        )
        scr.table.update_layout()
        _pump()
        self.assertTrue(scr.table.get_y() >= _bottom(scr.note))


class TestMenuLayout(_LayoutTestBase):
    def test_page_below_wrapped_title(self):
        # A long wallet name wraps the title: the page must clear the note.
        from gui.screens.menu import Menu

        scr = self.show(
            Menu([(1, "Item")], title="Wallet: " + "A" * 60, note="note")
        )
        self.assertTrue(scr.page.get_y() >= _bottom(scr.note))

    def test_page_position_unchanged_for_short_title(self):
        from gui.screens.menu import Menu

        scr = self.show(Menu([(1, "Item")], note="note"))
        self.assertEqual(scr.page.get_y(), 60 + scr.note.get_height())


class TestInputScreensLayout(_LayoutTestBase):
    def test_input_ta_position_preserved(self):
        # Default one-line note: the field stays at its previous y=170.
        from gui.screens.input import InputScreen

        scr = self.show(InputScreen())
        self.assertEqual(scr.ta.get_y(), 170)

    def test_input_ta_below_long_note(self):
        from gui.screens.input import InputScreen

        scr = self.show(InputScreen(note="l1\nl2\nl3\nl4"))
        self.assertTrue(scr.ta.get_y() >= _bottom(scr.note))

    def test_derivation_ta_position_preserved(self):
        # LVGL9 read-back hazard: DerivationScreen/NumericScreen build the
        # textarea with set_y() but (unlike InputScreen) never call
        # set_cursor_pos(), so get_y() reads back the pre-layout value (0)
        # until a layout pass resolves it. This is the same hazard
        # headless_gui_check.py and gui/screens/prompt.py:51-52 document, and
        # TARGET's own idiom is to resolve layout before a read-back -- so the
        # test does the same. The laid-out value is the source literal:
        # set_y(PADDING + 150) == 20 + 150 == 170.
        from gui.screens.input import DerivationScreen

        scr = self.show(DerivationScreen())
        scr.ta.update_layout()
        _pump()
        self.assertEqual(scr.ta.get_y(), 170)

    def test_numeric_ta_position_preserved(self):
        from gui.screens.input import NumericScreen

        scr = self.show(NumericScreen())
        scr.ta.update_layout()
        _pump()
        self.assertEqual(scr.ta.get_y(), 170)


class TestDevSettingsLayout(_LayoutTestBase):
    def test_switch_below_long_note(self):
        from gui.screens.settings import DevSettings

        scr = self.show(DevSettings(note="l1\nl2\nl3\nl4"))
        self.assertTrue(scr.usb_switch.get_y() >= _bottom(scr.note))


class TestWalletScreensLayout(_LayoutTestBase):
    def test_policy_below_wrapped_title(self):
        from apps.wallets.screens import ConfirmWalletScreen

        keys = [
            {
                "canonical": "xpub661MyMwAqR3f" * 2,
                "slip132": "zpub6vJxejsf" * 3,
                "mine": True,
                "is_nums": False,
                "is_private": False,
            }
        ]
        scr = self.show(ConfirmWalletScreen("A" * 50, "Native Segwit, 1-of-1", keys))
        self.assertTrue(scr.policy.get_y() >= _bottom(scr.title))

    def test_wallet_screen_policy_and_note_chained(self):
        from apps.wallets.screens import WalletScreen

        class FakeWallet:
            name = "A" * 50
            unused_recv = 0
            policy = "Native Segwit, 1-of-1"

            def get_address(self, idx, network=None, branch_index=0):
                return ("bc1q" + "a" * 42), 20

        scr = self.show(WalletScreen(FakeWallet(), "main"))
        self.assertTrue(scr.policy.get_y() >= _bottom(scr.title))
        self.assertTrue(scr.note.get_y() >= _bottom(scr.policy))