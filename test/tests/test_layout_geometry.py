"""Widget-level layout geometry regression tests (LVGL real geometry).

Ported from SOURCE (tab5-esp tab5/tests/test_layout.py:68-198): the
"fixed-y under a variable-height title/note" hazard -- every widget anchored
below the title must stay clear of a multi-line note or a wrapped
(user-controlled) title. The unix harness runs real LVGL (commit 4af835e inits
the display before the tests package imports), so actual geometry is asserted
at 480x800.

This file is the widget-level complement to test_layout_seam.py, which pins
the board-aware HOR_RES/VER_RES *expressions* at the 480x800 anchor; this file
asserts the *laid-out* geometry. test_layout_seam.py is not modified.

PORTED (8 tests, green on TARGET):
  TestPromptLayout        x2  (page below note / below title)
  TestMenuLayout          x1  (short-title page position)
  TestInputScreensLayout  x4  (ta y == 170; ta below a long note)
  TestDevSettingsLayout   x1  (usb_switch below a long note)

NOT PORTED -- 6 SOURCE tests reveal TARGET behavioral gaps (FINDINGS). Each
targets a layout fix that exists in SOURCE but is ABSENT from TARGET; per the
port rules the src is not fixed here, so these tests are not added (they would
keep the suite red). They are recorded below with evidence so the gaps are
visible and the fixes can be ported later:

  1. TestMnemonicPromptLayout.test_table_below_warning_note
  2. TestMnemonicPromptLayout.test_table_position_without_note
     SOURCE tab5/src/gui/screens/mnemonic.py:38-46 keeps the table on
     `self.table` and anchors it below the note when present. TARGET
     src/gui/screens/mnemonic.py:29-31 builds a LOCAL `table` (no self.table)
     and always anchors it to the title (+50), ignoring the note. The SOURCE
     tests read `scr.table`, so they error here with
     "AttributeError: 'MnemonicPrompt' object has no attribute 'table'"
     (verified headless). Gap: a multi-line import warning overlaps the table.

  3. TestMnemonicScreenLayout.test_table_below_multiline_note
     SOURCE tab5/src/gui/screens/mnemonic.py:16-28 keeps `self.note` and anchors
     the table below it. TARGET src/gui/screens/mnemonic.py:15-20 uses a local
     `lbl` note and anchors the table to the title (+30). The test reads
     `scr.note`, so it errors with
     "'NewMnemonicScreen' object has no attribute 'note'" (verified headless).
     Gap: a multi-line note overlaps the table.

  4. TestMenuLayout.test_page_below_wrapped_title
     SOURCE tab5/src/gui/screens/menu.py:14-18 pushes the page below a wrapped
     title's note bottom. TARGET src/gui/screens/menu.py:12-23 keeps
     y = y0 + note_height regardless of the title's real height. Verified
     headless with title="Wallet: "+"A"*60 (wraps to h=120): page.y=78 but
     note.bottom=163 -- the page overlaps the note AND the title. Gap: a long
     wallet name overlaps the menu page.

  5. TestWalletScreensLayout.test_policy_below_wrapped_title
     SOURCE tab5/src/apps/wallets/screens.py:142-143 anchors the policy label
     below the (user-controlled, wrapping) title. TARGET
     src/apps/wallets/screens.py:130 (_build_screen) places it at a fixed
     y=75. Verified headless with name="A"*50 (title wraps, bottom=140):
     policy.y=75 < 140 -- overlap. Gap: a long wallet name overlaps the policy.

  6. TestWalletScreensLayout.test_wallet_screen_policy_and_note_chained
     SOURCE tab5/src/apps/wallets/screens.py:30-31 anchors the policy below the
     title. TARGET src/apps/wallets/screens.py:26 places it at a fixed y=55.
     Verified headless with name="A"*50: policy.y=55 < title.bottom=140 --
     overlap. Gap: same as (5) on the WalletScreen.

All six are the same class of bug SOURCE fixed in the 2026-11 GUI overlap
audit: absolute-y widgets under a variable-height (user-controlled) title/note.
Port the corresponding src fixes, then these six tests can be added verbatim.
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


class TestMenuLayout(_LayoutTestBase):
    # test_page_below_wrapped_title is NOT ported: TARGET lacks SOURCE's
    # wrapped-title page push (see the module docstring, finding 4).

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


# TestMnemonicPromptLayout, TestMnemonicScreenLayout and
# TestWalletScreensLayout are NOT ported: TARGET lacks the corresponding
# layout fixes (see the module docstring, findings 1-3 and 5-6).