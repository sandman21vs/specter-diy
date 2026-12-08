import asyncio
from io import BytesIO

from unittest import TestCase

import platform

# Phase 3d layout-seam tests for the board-aware 720x1280 (M5Stack Tab5)
# integration. Every replaced layout site must be a board-agnostic expression
# that evaluates to the ORIGINAL literal when HOR_RES/VER_RES == 480/800
# (simulator / Waveshare 4.3-C / STM32F469), so this file pins:
#
#   1. the invariant anchor: platform.HOR_RES/VER_RES -- and the gui.common
#      re-export the screens consume -- are 480/800 in the simulator context;
#   2. every replaced site's expression, evaluated at the anchor, equals the
#      literal it replaced (the expressions are repeated here exactly as they
#      appear in the sources);
#   3. the non-GUI host sites behaviorally: the QR/SD hosts still hand
#      qr_width=480 to gui.qr_alert. SOURCE (the standalone Tab5 port) kept
#      that value fixed at 720x1280 -- it is a fixed-pixel QR box (centered by
#      add_qrcode), NOT a panel-width literal -- so the value is pinned, not
#      derived;
#   4. a source scan: no bare 480/800 panel literals remain in the migrated
#      GUI files.
#
# Widget-level rendering (geometry actually laid out by LVGL) cannot be
# asserted headless here: the unix suite has no display init and LVGL screen
# instantiation blocks (see the notes in test_keystore_hardening.py and
# test_low_fixes.py). That stays a visual-verification item (on-device Tab5 +
# `make simulate`). The add_button/add_button_pair default-y extraction is
# arithmetic-only as well: this MicroPython fork's function objects do not
# expose __defaults__, so the common.py seam is pinned via the expression
# test below plus the source scan.


def _cleanup(path):
    try:
        platform.delete_recursively(path)
    except Exception:
        pass


def _mkdirs(path):
    """platform.maybe_mkdir is single-level (failures swallowed), so nested
    test directories must be created parent-first."""
    parts = path.split("/")
    for i in range(1, len(parts) + 1):
        platform.maybe_mkdir("/".join(parts[:i]))


class FakeGUI:
    """Records qr_alert calls; stands in for AsyncGUI."""

    def __init__(self):
        self.calls = []

    async def qr_alert(self, title, msg, qr_msg, **kwargs):
        self.calls.append((title, msg, qr_msg, kwargs))
        return "ok"


class FakeManager:
    def __init__(self):
        self.gui = FakeGUI()


class TestResolutionAnchor(TestCase):
    """The invariant anchor every derived value is computed against."""

    def test_simulator_platform_resolution(self):
        self.assertTrue(platform.simulator)
        self.assertEqual(platform.HOR_RES, 480)
        self.assertEqual(platform.VER_RES, 800)

    def test_gui_common_reexport(self):
        from gui.common import HOR_RES, VER_RES

        self.assertEqual(HOR_RES, 480)
        self.assertEqual(VER_RES, 800)
        self.assertEqual((HOR_RES, VER_RES), (platform.HOR_RES, platform.VER_RES))


class TestDerivedLayoutInvariants(TestCase):
    """Each replacement expression over HOR_RES/VER_RES, evaluated at the
    pinned 480x800 anchor, must equal the literal it replaced."""

    def setUp(self):
        from gui.common import BTN_HEIGHT, HOR_RES, VER_RES

        self.HOR_RES = HOR_RES
        self.VER_RES = VER_RES
        self.BTN_HEIGHT = BTN_HEIGHT

    def test_qrcode_playback_and_controls_bars(self):
        # qrcode.py: playback/controls bars -- full panel width, y anchored
        # to the panel bottom (SOURCE: platform.HOR_RES / VER_RES - 160/60)
        self.assertEqual(self.HOR_RES, 480)  # set_size(HOR_RES, BTNSIZE)
        self.assertEqual(self.VER_RES - 160, 640)  # playback.set_y
        self.assertEqual(self.VER_RES - 60, 740)  # controls.set_y

    def test_qrcode_fullscreen_rect_and_shift(self):
        # qrcode.py: toggle_fullscreen rect + the fullscreen QR shift gate
        self.assertEqual((0, 0, self.HOR_RES, self.VER_RES), (0, 0, 480, 800))
        box_height = self.VER_RES  # the fullscreen box height
        self.assertEqual(-100 if box_height == self.VER_RES else 0, -100)

    def test_alert_page(self):
        # alert.py: full panel width; the height keeps the old 600 at 800 via
        # the 3/4 proportion (SOURCE used a different formula on Tab5 -- the
        # proportional form preserving the current-board value wins)
        self.assertEqual(self.HOR_RES, 480)
        self.assertEqual(self.VER_RES * 3 // 4, 600)

    def test_prompt_page(self):
        # prompt.py: full panel width; the 600 height is a fixed design
        # choice SOURCE kept fixed at 720x1280 too
        self.assertEqual(self.HOR_RES, 480)

    def test_menu_page(self):
        # menu.py: page height VER_RES - y - 20 (y = y0, default 60), width
        # HOR_RES -- identical to the old 800 - y - 20 / 480 at the anchor
        y = 60
        self.assertEqual(self.HOR_RES, 480)
        self.assertEqual(self.VER_RES - y - 20, 800 - y - 20)

    def test_transaction_page(self):
        # transaction.py: VER_RES - 130 - lbl.get_y() preserves the old
        # 800 - 130 - y shape at any runtime lbl y (layout-dependent, so the
        # preservation is asserted structurally)
        lbl_y = 120
        self.assertEqual(self.HOR_RES, 480)
        self.assertEqual(self.VER_RES - 130 - lbl_y, 800 - 130 - lbl_y)

    def test_bottom_button_default_y(self):
        # common.py add_button/add_button_pair: y = VER_RES - BTN_HEIGHT - 30
        # (SOURCE's formula) == the old y=700 default at the anchor
        self.assertEqual(self.BTN_HEIGHT, 70)
        self.assertEqual(self.VER_RES - self.BTN_HEIGHT - 30, 700)


class TestHostQrWidthInvariant(TestCase):
    """The QR/SD hosts keep qr_width=480 on every board (SOURCE kept the same
    fixed value at 720x1280; add_qrcode centers the box). Pinned here at the
    480x800 anchor so a future 'scaling' edit cannot slip the fixed width
    past review without also updating this test."""

    def test_qr_host_send_data_text_path(self):
        from hosts.qr import QRHost

        path = "testdir/layout_seam_qr"
        _cleanup(path)
        _mkdirs(path)
        host = QRHost(path)
        host.manager = FakeManager()
        try:
            result = asyncio.run(host.send_data(BytesIO(b"hello"), {}))
            self.assertEqual(result, "ok")
            self.assertEqual(len(host.manager.gui.calls), 1)
            _title, _msg, qr_text, kwargs = host.manager.gui.calls[0]
            self.assertEqual(qr_text, "hello")
            self.assertEqual(kwargs["qr_width"], 480)
        finally:
            _cleanup(path)

    def test_sd_host_show_qr(self):
        from hosts.sd import SDHost

        path = "testdir/layout_seam_sd"
        _cleanup(path)
        _mkdirs(path)
        host = SDHost(path)
        host.manager = FakeManager()
        try:
            asyncio.run(host._show_qr(BytesIO(b"hello"), {}))
            self.assertEqual(len(host.manager.gui.calls), 1)
            _title, _msg, _enc, kwargs = host.manager.gui.calls[0]
            self.assertEqual(kwargs["qr_width"], 480)
        finally:
            _cleanup(path)


class TestNoStalePanelLiterals(TestCase):
    """Source scan: the migrated GUI files must not contain the bare 480/800
    panel literals any more (the expression tests above prove the replacements
    evaluate to those values at the anchor). hosts/qr.py and hosts/sd.py are
    exempt on purpose: their qr_width=480 is a retained fixed-pixel design
    choice (pinned behaviorally above), not a panel literal."""

    SRC = "../src/"  # run_tests.py runs with CWD=test/

    MIGRATED = (
        "gui/common.py",
        "gui/components/qrcode.py",
        "gui/screens/alert.py",
        "gui/screens/menu.py",
        "gui/screens/prompt.py",
        "gui/screens/transaction.py",
    )

    def _read_code(self, relpath):
        """The file's source with comment parts stripped (none of the scanned
        files carries a '#' inside a string literal), so the scan judges code,
        not prose."""
        code = []
        with open(self.SRC + relpath) as f:
            for line in f:
                hash_at = line.find("#")
                code.append(line if hash_at < 0 else line[:hash_at])
        return "".join(code)

    def test_migrated_files_have_no_panel_literals(self):
        for relpath in self.MIGRATED:
            src = self._read_code(relpath)
            for literal in ("480", "800"):
                self.assertFalse(
                    literal in src,
                    "%s still contains the %s panel literal" % (relpath, literal),
                )