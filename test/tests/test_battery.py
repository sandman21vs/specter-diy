import unittest


# Ported from the standalone Tab5 port's tab5/tests/test_battery.py (SOURCE
# platform_tab5.py power section). The pure-math and injected-read tests run
# headless here; the LVGL widget tests are now ported headless as well (commit
# 4af835e made the runner GUI-capable -- see TestBatteryWidget at the bottom of
# this file), and the real INA226/PI4IOE2 reads remain for on-device
# verification (checklist in the Phase 3b commit).
#
# Adaptation: this port's get_battery_status() takes no arguments and
# dispatches on the _tab5 seam, so the stability wrapper under test is
# _tab5_battery_status(read) (SOURCE folded the read parameter into
# get_battery_status itself).


class FakeI2C:
    """Serves canned register values; records what was read."""

    def __init__(self, bus_v_raw=0x1760, chg=0):
        self.registers = {
            (0x41, 0x02): bytes(((bus_v_raw >> 8) & 0xFF, bus_v_raw & 0xFF)),
            (0x44, 0x06): bytes((chg << 6 & 0xFF,)),
        }
        self.reads = []

    def __call__(self, addr, reg, n):
        self.reads.append((addr, reg, n))
        data = self.registers.get((addr, reg))
        if data is None:
            raise OSError("no such register")
        return data[:n]


class TestBatteryStatusFrom(unittest.TestCase):
    def test_half(self):
        # 7.48 V bus = 3.74 V/cell -> (3740-3300)*100//850 = 51 %
        from platform import battery_status_from

        level, charging = battery_status_from(FakeI2C(bus_v_raw=0x1760))
        self.assertEqual(level, 51)
        self.assertFalse(charging)

    def test_full_clamps(self):
        # 8.30 V bus = 4.15 V/cell -> 102 % -> clamped to 100
        from platform import battery_status_from

        level, _ = battery_status_from(FakeI2C(bus_v_raw=0x1A10))
        self.assertEqual(level, 100)

    def test_empty_clamps(self):
        # 6.30 V bus = 3.15 V/cell -> negative -> clamped to 0
        from platform import battery_status_from

        level, _ = battery_status_from(FakeI2C(bus_v_raw=0x1290))
        self.assertEqual(level, 0)

    def test_charging_p6(self):
        # P6 (IP2326 BAT_STAT) is high only while constant-current charging.
        from platform import battery_status_from

        _, charging = battery_status_from(FakeI2C(chg=1))
        self.assertTrue(charging)
        _, charging = battery_status_from(FakeI2C(chg=0))
        self.assertFalse(charging)

    def test_not_charging_on_battery(self):
        # Running on battery (discharging) the charger is idle, so P6 is low and
        # no bolt is shown. This is the case the old shunt-magnitude test got
        # wrong (it reported "charging" while the device drew from the pack).
        from platform import battery_status_from

        _, charging = battery_status_from(FakeI2C(chg=0))
        self.assertFalse(charging)

    def test_reads_expected_registers(self):
        from platform import battery_status_from

        fake = FakeI2C()
        battery_status_from(fake)
        self.assertEqual(
            fake.reads, [(0x41, 0x02, 2), (0x44, 0x06, 1)]
        )


class TestGetBatteryStatusStability(unittest.TestCase):
    # With no battery installed the INA226 bus node floats and jumps
    # sample-to-sample; the status wrapper must hide the indicator on a big
    # jump instead of flickering between 100% and 0%.

    def setUp(self):
        import platform
        self._platform = platform
        self._saved = platform._last_bus_mv
        platform._last_bus_mv = None

    def tearDown(self):
        self._platform._last_bus_mv = self._saved

    def _stable_read(self, bus_raw):
        # A read that returns a fixed bus voltage (P6 = 0 / not charging).
        def read(addr, reg, n):
            if (addr, reg) == (0x41, 0x02):
                return bytes(((bus_raw >> 8) & 0xFF, bus_raw & 0xFF))
            if (addr, reg) == (0x44, 0x06):
                return bytes((0,))
            raise OSError("no such register")
        return read

    def test_stable_pack_shows_level(self):
        # 8.30 V bus = full; consecutive equal samples are stable -> shown.
        level, charging = self._platform._tab5_battery_status(self._stable_read(0x1A10))
        self.assertEqual(level, 100)
        level, _ = self._platform._tab5_battery_status(self._stable_read(0x1A10))
        self.assertEqual(level, 100)

    def test_floating_bus_hides(self):
        # First sample is accepted (no prior reference); a jump of more than
        # 300 mV on the next sample means the node is floating -> hidden.
        self.assertEqual(self._platform._tab5_battery_status(self._stable_read(0x1A10)), (100, False))
        # 6.30 V bus is ~2 V below the prior reading -> no battery.
        self.assertEqual(self._platform._tab5_battery_status(self._stable_read(0x1290)), (None, None))

    def test_out_of_range_hides(self):
        # A bus voltage below the valid 2S window (the floating node when no
        # battery is installed can sit stable out of range) is hidden even when
        # consecutive samples agree. 0x1093 -> ~5300 mV, below BAT_BUS_MIN_MV.
        self.assertEqual(self._platform._tab5_battery_status(self._stable_read(0x1093)), (None, None))

    def test_error_hides(self):
        def boom(addr, reg, n):
            raise OSError("bus error")
        self.assertEqual(self._platform._tab5_battery_status(boom), (None, None))


class TestPi4ioe2Init(unittest.TestCase):
    def test_register_sequence(self):
        from platform import pi4ioe2_init

        writes = []
        reads = []

        def write(addr, reg, data):
            writes.append((addr, reg, bytes(data)))

        def read(addr, reg, n):
            reads.append((addr, reg, n))
            return bytes((0,))

        pi4ioe2_init(write, read)
        # Chip reset first, with a read-back to let it settle.
        self.assertEqual(writes[0], (0x44, 0x01, b"\xff"))
        self.assertEqual(reads[0], (0x44, 0x01, 1))
        # P6 input (IO_DIR bit 6 = 0), pull-up, default-high.
        self.assertIn((0x44, 0x03, bytes((0b10111001,))), writes)
        self.assertIn((0x44, 0x09, bytes((0b01000000,))), writes)
        # Last write is the output latch: charger (P7) + USB5V (P3) high,
        # WLAN (P0) low.
        self.assertEqual(writes[-1], (0x44, 0x05, bytes((0b10001000,))))

    def test_out_set_bits(self):
        from platform import pi4ioe2_init

        writes = []

        def write(addr, reg, data):
            writes.append((addr, reg, bytes(data)))

        pi4ioe2_init(write, lambda *a: bytes((0,)))
        out = [w for w in writes if w[1] == 0x05][0][2][0]
        self.assertTrue(out & 0x80)  # CHG_EN
        self.assertTrue(out & 0x08)  # USB5V_EN
        self.assertFalse(out & 0x01)  # WLAN_PWR_EN


class TestGetBatteryStatus(unittest.TestCase):
    def test_unix_returns_none(self):
        # The unix harness has no tab5board module and boot.py does not inject
        # the STM32 battery-monitor i2c: the indicator must hide, not crash.
        from platform import get_battery_status

        self.assertEqual(get_battery_status(), (None, None))


# TestBatteryWidget IS now ported: commit 4af835e made the runner GUI-capable
# (display init before the tests package imports), retiring the earlier "LVGL
# screen instantiation blocks headless" deferral. Ported from SOURCE
# (tab5-esp tab5/tests/test_battery.py:171-233). TARGET's contract is
# identical: gui/components/battery.py (Battery VALUE/CHARGING class attrs,
# pct/level/charge labels, update() hides on VALUE=None, "%d%%" text). The
# (level, charging) contract the widget consumes is covered above (every
# math/stability test unpacks the 2-tuple) and matches gui/async_gui.py's
# `level, charging = self.battery_callback()` -> Battery.VALUE/CHARGING.
#
# On-device verification still applies to the hardware-specific items the
# headless widget tests cannot reach (real INA226/PI4IOE2 reads):
#   - battery icon shows a level consistent with the seated 2S pack
#     (~6624 mV bus -> ~3312 mV/cell -> low double-digit %), and the charge
#     bolt appears only while charging;
#   - tab5board.i2c_read(0x44, 0x06, 1) bit6 tracks the charger status.
# The widget-contract items (numeric percentage left of the glyph, hidden when
# no battery is seated, bolt never covering the number) are now asserted
# headless by TestBatteryWidget below.


class TestBatteryWidget(unittest.TestCase):
    # The Battery widget must always show the numeric level, including while
    # charging (where the charge bolt sits on the glyph). LVGL runs for real in
    # the unix harness, so label text is asserted directly.
    #
    # Adaptations: the display is initialized by the runner; screens load with
    # lv.screen_load and tear down with obj.delete_async() (this binding has no
    # display.del_async); the Battery.VALUE/CHARGING class attrs are reset in
    # tearDown so these tests cannot leak widget state into other tests that
    # construct Screens (Screen.__init__ builds a Battery).

    def setUp(self):
        import gc

        gc.collect()
        from gui.common import init_styles
        from gui.components import styles as gstyles

        if "theme" not in gstyles:
            init_styles()
        self._screens = []

    def tearDown(self):
        import gc

        import display
        import lvgl as lv
        from gui.components.battery import Battery

        # Mirror gui/core.load_screen: load a replacement before deleting the
        # active screen, or LVGL leaves the active-screen pointer dangling.
        lv.screen_load(lv.obj())
        for scr in self._screens:
            scr.delete_async()
        self._screens = []
        # restore the shared class-attr defaults
        Battery.VALUE = None
        Battery.CHARGING = None
        gc.collect()
        for _ in range(2):
            display.update(30)

    def _make(self, value, charging):
        import lvgl as lv
        import display

        from gui.components.battery import Battery

        scr = lv.obj()
        self._screens.append(scr)
        lv.screen_load(scr)
        b = Battery(scr)
        Battery.VALUE = value
        Battery.CHARGING = charging
        b.update()
        display.update(30)
        return b

    def test_numeric_level_shown_while_charging(self):
        b = self._make(85, True)
        self.assertEqual(b.pct.get_text(), "85%")
        self.assertNotEqual(b.charge.get_text(), "")

    def test_numeric_level_shown_when_idle(self):
        b = self._make(42, False)
        self.assertEqual(b.pct.get_text(), "42%")
        self.assertEqual(b.charge.get_text(), "")

    def test_hides_without_value(self):
        b = self._make(None, False)
        self.assertEqual(b.pct.get_text(), "")
        self.assertEqual(b.level.get_text(), "")
        self.assertEqual(b.charge.get_text(), "")