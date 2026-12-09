"""Back/QR button wrapper retention.

Ported from SOURCE (tab5-esp tab5/tests/test_back_button_retention.py,
commit 6281517e4) -- the retention-attribute subset of SOURCE :74-109.

Regression test: LVGL button wrappers must be retained by their owning
screen. The binding's event trampoline drops events for wrappers the GC has
collected (stale user_data), so an unretained wrapper created in a screen's
__init__ degrades to a dead button rather than a crash (rendered, highlighted
on press, no navigation) -- the "dropped stale-wrapper events" failure mode.
Menu's Back button (menu.py add_back_button), QRAlert's transcribe toggle and
QRWithSD's save button were all created with the wrapper discarded, so GC
collected them mid-screen and every tap was silently dropped. The
gc.collect() before each usability check is the trigger: pre-fix it collected
the (unretained) wrapper.

ADAPTATION -- no indev in this unix binding: SOURCE's tap-driven variants
(test_menu_back_button_tap_triggers_value, the QRAlert spacing-toggle and the
QRWithSD save-value assertions) inject synthetic taps through a TapInjector
built on lv.indev_create, which is misbound here (harness note: do not attempt
touch simulation); obj.send_event(code) also needs a second (param) argument
in this binding, so it cannot stand in for a tap either. The portable subset
is therefore ported: the retained wrapper must exist, survive gc.collect()
while the screen is alive, and stay usable (geometry read-back). The
callback-firing half of the failure mode is on-device verification.

CAVEAT (documented finding, NOT fixed here): TARGET's binding carries each
object's callbacks in a per-registration dict hung off the mp_lv_obj struct
(f469-disco/usermods/udisplay_f469/lv_mpy.c mp_get_callbacks :216-226,
:769-773). Whether that dict is independently rooted (vs. kept alive only by
the wrapper) decides if retaining the wrapper alone is a complete cure for the
stale-wrapper failure mode; SOURCE's c71c99b9f unrooted exactly such dicts.
Retention is necessary but possibly not sufficient -- flagged for review.
"""

import gc

import unittest

import display
import lvgl as lv


class TestButtonRetention(unittest.TestCase):
    def setUp(self):
        gc.collect()
        from gui.common import init_styles
        from gui.components import styles

        # Re-initializing while earlier tests' LVGL objects are alive dangles
        # their raw style pointers; skip when styles already exist.
        if "theme" not in styles:
            init_styles()
        self._screens = []

    def tearDown(self):
        # Mirror gui/core.load_screen: load the replacement before deleting the
        # old screen, or LVGL leaves the active-screen pointer dangling. This
        # binding exposes delete_async() on the object (no display.del_async).
        lv.screen_load(lv.obj())
        for scr in self._screens:
            scr.delete_async()
        self._screens = []
        gc.collect()
        for _ in range(2):
            display.update(30)

    def show(self, scr):
        self._screens.append(scr)
        lv.screen_load(scr)
        for _ in range(2):
            display.update(30)
        return scr

    def test_menu_back_button_retained(self):
        from gui.screens.menu import Menu

        scr = self.show(Menu(buttons=[(1, "One")], last=(255, None)))
        self.assertIsNotNone(scr.back_button)
        gc.collect()
        # The wrapper must survive GC while the screen is alive and stay
        # usable (a stale wrapper's events are dropped by the trampoline).
        self.assertTrue(scr.back_button.get_y() >= 0)

    def test_qralert_transcribe_btn_retained(self):
        from gui.screens.qralert import QRAlert

        scr = self.show(
            QRAlert(title="QR Alert!", message="m" * 20, transcribe=True)
        )
        self.assertIsNotNone(scr.transcribe_btn)
        gc.collect()
        self.assertTrue(scr.transcribe_btn.get_y() >= 0)

    def test_qrwithsd_save_btn_retained(self):
        from apps.bip85 import QRWithSD

        scr = self.show(QRWithSD(title="Derived key", message="wif" * 5))
        self.assertIsNotNone(scr.save_sd_btn)
        gc.collect()
        self.assertTrue(scr.save_sd_btn.get_y() >= 0)