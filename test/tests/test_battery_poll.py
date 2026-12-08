"""Battery widget regression tests for the Tab5 "00%" bug report.

Two independent defects were behind the reported "00% while charging":

1. Polling freeze: the platform layer hides the indicator on
   (None, None) samples (no pack, floating bus, charging-handoff
   transients), but AsyncGUI.update_battery returned on the first None,
   killing the polling task and freezing the widget at the last drawn
   value. Invalid samples now flow through the widget's existing
   hide-on-None path and polling continues.

2. Width truncation: on-device measurement (Tab5, theme-default
   montserrat_22 via common.py's theme_default_init) put the level-glyph
   label at 28px, the gap at 6px and "100%" at 57px -- 91px of content
   in SOURCE's fixed 84px widget, so the leading "1" was clipped at the
   parent's left edge and a full pack rendered as "00%". The width pin
   below keeps the widget at or above the measured need; real LVGL
   layout cannot be asserted headless (no display init in this unix
   suite), so this guards the regression, the device confirms the fix.

The fake screen avoids instantiating the real lv.obj widget, which
blocks headless (see notes in test_keystore_hardening.py). The vendored
runner has no assertGreaterEqual, so comparisons use assertTrue form.
"""

import asyncio

from unittest import TestCase

from gui.async_gui import AsyncGUI
from gui.components.battery import Battery


class _PollDone(Exception):
    pass


class _FakeBatteryWidget:
    def __init__(self):
        self.updates = 0

    def update(self):
        self.updates += 1


class _FakeScr:
    def __init__(self):
        self.battery = _FakeBatteryWidget()


class TestBatteryPollSurvivesInvalidSamples(TestCase):
    def setUp(self):
        self._saved = (Battery.VALUE, Battery.CHARGING)

    def tearDown(self):
        Battery.VALUE, Battery.CHARGING = self._saved

    def _run_samples(self, samples):
        gui = AsyncGUI()
        gui.scr = _FakeScr()
        seen = []

        def callback():
            # record the applied state BEFORE this sample is applied
            seen.append((Battery.VALUE, Battery.CHARGING))
            if len(seen) > len(samples):
                raise _PollDone()
            return samples[len(seen) - 1]

        gui.set_battery_callback(callback, dt=0)
        try:
            asyncio.run(gui.update_battery(0))
        except _PollDone:
            pass
        return seen, gui

    def test_polling_recovers_after_invalid_sample(self):
        samples = [(85, False), (None, None), (90, True)]
        seen, gui = self._run_samples(samples)
        # the invalid sample must be applied (hide), not abort the loop
        self.assertTrue(
            seen == [(None, None), (85, False), (None, None), (90, True)],
            "applied-state sequence %r != recovery expected" % (seen,),
        )
        self.assertTrue(Battery.VALUE == 90, "final VALUE %r != 90" % (Battery.VALUE,))
        self.assertTrue(Battery.CHARGING is True, "final CHARGING %r != True" % (Battery.CHARGING,))
        # every applied sample refreshed the widget (including the hide)
        self.assertTrue(gui.scr.battery.updates == 3, "widget updates %r != 3" % (gui.scr.battery.updates,))

    def test_hide_sample_sets_value_none(self):
        samples = [(None, None), (50, False)]
        seen, gui = self._run_samples(samples)
        self.assertTrue(
            seen == [(None, None), (None, None), (50, False)],
            "applied-state sequence %r != hide-then-recover" % (seen,),
        )
        self.assertTrue(Battery.VALUE == 50, "final VALUE %r != 50" % (Battery.VALUE,))


class TestBatteryWidgetWidthFits100Pct(TestCase):
    """Source scan pin: the widget width must cover the measured content
    need for "100%" (level glyph 28px + gap 6px + number 57px = 91px at
    the theme-default montserrat_22). battery.py has exactly one
    set_size(W, H) call; the scan parses its width constant."""

    SRC = "../src/"  # run_tests.py runs with CWD=test/
    MIN_WIDTH = 91  # measured on-device Tab5, 2026-12-08

    def test_width_covers_100_percent(self):
        with open(self.SRC + "gui/components/battery.py") as f:
            code = f.read()
        idx = code.find("set_size(")
        self.assertTrue(idx >= 0, "no set_size( call in battery.py")
        digits = []
        for ch in code[idx + len("set_size("):]:
            if "0" <= ch <= "9":
                digits.append(ch)
            elif ch in ", )":
                break
        width = int("".join(digits)) if digits else 0
        self.assertTrue(
            width >= self.MIN_WIDTH,
            "widget width %d < %d px measured need -- 100%% would clip"
            % (width, self.MIN_WIDTH),
        )