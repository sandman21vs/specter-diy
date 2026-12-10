"""Camera build-wiring pins for the Tab5 port (phase 3e).

The Tab5's SC202CS camera (MIPI-CSI, RAW8 1280x720@30 -> ISP -> RGB565)
enters the build through the same p4camera ESP-IDF component as the
Waveshare's OV5647/SC2336, board-parameterized: env.sh must hand the
Tab5 build the idf_components dir (p4camera + k_quirc + the managed
espressif/esp_video dependency), the usermod selection must include
camera_p4 on the Tab5 branch, the Tab5 sdkconfig fragment must enable
the SC202CS sensor (uppercase Kconfig symbols -- the managed
esp_cam_sensor resolved by esp_video ^2 is 2.4.x, while SOURCE's
vendored 0.7.1 used lowercase), and p4camera.c must know the sensor.

These scans pin the wiring so a refactor cannot silently drop the
camera from one board again. Real behavior is verified on-device
(camera.init() -> "SC202CS", frames stream, QR scan) -- headless tests
cannot exercise V4L2/CSI.
"""

from unittest import TestCase


class TestTab5CameraWiring(TestCase):
    ROOT = "../ports/esp32p4/"  # run_tests.py runs with CWD=test/

    def _read(self, relpath):
        with open(self.ROOT + relpath) as f:
            return f.read()

    def test_env_sh_gives_tab5_idf_components(self):
        # The Tab5 branch used to empty MP_EXTRA_COMPONENTS ("camera is a
        # later phase"); with the camera wired, the Tab5 build must get the
        # same idf_components dir as Waveshare (p4camera + k_quirc).
        sh = self._read("tools/env.sh")
        self.assertTrue(
            'MP_EXTRA_COMPONENTS=""' not in sh,
            "env.sh still empties MP_EXTRA_COMPONENTS -- camera cannot build for Tab5",
        )

    def test_usermod_selection_includes_camera_on_tab5_branch(self):
        cmake = self._read("components/micropython.cmake")
        start = cmake.find('if(MICROPY_BOARD STREQUAL "M5STACK_TAB5")')
        self.assertTrue(start >= 0, "Tab5 branch not found in micropython.cmake")
        end = cmake.find("else()", start)
        self.assertTrue(end > start, "Tab5 if-branch has no else() terminator")
        branch = cmake[start:end]
        self.assertTrue(
            "camera_p4" in branch,
            "Tab5 branch does not include camera_p4 -- no camera module in the build",
        )

    def test_tab5_sdkconfig_enables_sc202cs(self):
        sdk = self._read("boards/M5STACK_TAB5/sdkconfig.board")
        for needle in (
            "CONFIG_CAMERA_SC202CS=y",
            "CONFIG_CAMERA_SC202CS_MIPI_RAW8_1280X720_30FPS=y",
            "CONFIG_ESP_VIDEO_ENABLE_DVP_VIDEO_DEVICE=n",
        ):
            self.assertTrue(
                needle in sdk, "Tab5 sdkconfig.board is missing %s" % needle
            )

    def test_p4camera_knows_sc202cs(self):
        c = self._read("idf_components/p4camera/p4camera.c")
        self.assertTrue(
            "SC202CS" in c, "p4camera.c has no SC202CS support -- probe would miss the Tab5 sensor"
        )