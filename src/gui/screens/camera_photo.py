import time
import lvgl as lv
from ..common import add_label, add_button_pair
from ..decorators import on_release
from .camera_scan import FRAME_WIDTH, PREVIEW_SIZE
from .screen import Screen

RED = lv.color_hex(0xD0342C)
YELLOW = lv.color_hex(0xFFC400)
GREEN = lv.color_hex(0x00C853)
# how often the picture is rated
RATE_MS = 400
# a camera that delivers nothing for this long does not hold up the new key
NO_PICTURE_MS = 4000


class CameraPhotoScreen(Screen):
    """
    Live picture and how much randomness it holds. The value is True when the
    user takes the picture or no picture comes, False on "Back".
    """

    def __init__(self, entropy):
        super().__init__()
        import camera
        import display

        self._camera = camera
        self._display = display
        self._entropy = entropy
        self._level = None

        self.title = add_label("Photo for your new key", scr=self, style="title")
        self.preview = lv.image(self)
        camera.flush()
        self._buffer = camera.preview(PREVIEW_SIZE, PREVIEW_SIZE)
        display.image_rgb565(self.preview, self._buffer, PREVIEW_SIZE, PREVIEW_SIZE)
        self.preview.align_to(self.title, lv.ALIGN.OUT_BOTTOM_MID, 0, 20)
        self.preview.set_style_outline_width(FRAME_WIDTH, 0)
        self.preview.set_style_outline_color(RED, 0)

        self.level = add_label("Entropy: ...", scr=self, style="title")
        self.level.align_to(self.preview, lv.ALIGN.OUT_BOTTOM_MID, 0, 20)
        self.note = add_label(
            "Point the camera at something with many colors and details.\n"
            "The picture is mixed with the chip's own random numbers.",
            scr=self, style="hint",
        )
        self.note.align_to(self.level, lv.ALIGN.OUT_BOTTOM_MID, 0, 10)
        add_button_pair(
            lv.SYMBOL.LEFT + " Back", on_release(lambda: self.set_value(False)),
            lv.SYMBOL.IMAGE + " Take photo", on_release(self.take),
            scr=self,
        )
        self._frames = camera.preview_frames()
        self._frame_at = self._rated_at = time.ticks_ms()
        self.add_event_cb(self._on_delete, lv.EVENT.DELETE, None)

    def refresh(self):
        # keeps the camera running, codes in the picture don't matter
        try:
            self._camera.scan()
        except Exception:
            pass
        now = time.ticks_ms()
        frames = self._camera.preview_frames()
        if frames == self._frames:
            if time.ticks_diff(now, self._frame_at) > NO_PICTURE_MS:
                self.set_value(True)
            return
        self._frames, self._frame_at = frames, now
        self._display.image_changed(self.preview)
        if self._level is None or time.ticks_diff(now, self._rated_at) > RATE_MS:
            self._rated_at = now
            self.rate()

    def rate(self):
        bits = self._entropy.picture_bits(self._buffer)
        if bits < self._entropy.LOW:
            level = ("low", RED)
        elif bits < self._entropy.HIGH:
            level = ("medium", YELLOW)
        else:
            level = ("high", GREEN)
        if level != self._level:
            self._level = level
            self.level.set_text("Entropy: " + level[0])
            self.level.set_style_text_color(level[1], 0)
            self.preview.set_style_outline_color(level[1], 0)

    def take(self):
        if self._level is None:
            return
        # the picture on the screen now, not the one rated before
        self.rate()
        if self._level[0] == "low":
            self.note.set_text(
                "This picture is too dark or too plain.\n"
                "Point the camera at something else."
            )
            return
        self.set_value(True)

    def _on_delete(self, event):
        self._camera.preview_off()
