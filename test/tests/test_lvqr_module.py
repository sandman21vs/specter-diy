"""lvqr module-resolution gate.

Ported from SOURCE (tab5-esp tab5/tests/test_lvqr_module.py) nearly verbatim.

The real lvqr is frozen from libs/common (the unix runner puts
../f469-disco/libs/common on sys.path; on-device it is frozen via the build
manifest). A src/lvqr.py stub copied to / by a deploy step would shadow it
(sys.path[0] is "/") and lack QRCode, breaking gui/components/qrcode.py:102
(`self.qr = lvqr.QRCode(self)`). Frozen modules report a bare __file__
('lvqr.py'), so discriminate by API rather than path: the stub defined only
qr_create/qr_free, while the real module defines QRCode(lv.qrcode)
(libs/common/lvqr.py:3).
"""

import unittest

import lvqr


class TestLvqrModule(unittest.TestCase):
    def test_real_module_resolves(self):
        self.assertTrue(hasattr(lvqr, "QRCode"))

    def test_stub_api_absent(self):
        self.assertFalse(hasattr(lvqr, "qr_create"))
        self.assertFalse(hasattr(lvqr, "qr_free"))