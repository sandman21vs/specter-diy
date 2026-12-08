"""Battery polling must survive invalid samples.

The platform layer hides the indicator on (None, None) samples (no pack,
floating bus, charging-handoff transients). The polling task must keep
running so the widget recovers on the next valid sample -- the old
`return` on None killed the task and froze the widget at the last drawn
value (observed on Tab5: a bogus 0% transient stranded the widget until
reboot). Drives AsyncGUI.update_battery headless with a scripted
callback; the vendored runner has no assertGreaterEqual, so comparisons
use assertTrue form. The fake screen avoids instantiating the real lv.obj
widget, which blocks headless (see notes in test_keystore_hardening.py).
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