import lvgl as lv
from .screen import Screen
from ..common import add_label, add_button, add_button_label, HOR_RES, VER_RES
from ..components import styles
from ..decorators import on_release


class Alert(Screen):
    def __init__(
        self, title, message, button_text=(lv.SYMBOL.LEFT + " Back"), note=None
    ):
        super().__init__()
        self.title = add_label(title, scr=self, style="title")
        obj = self.title
        if note is not None:
            self.note = add_label(note, scr=self, style="hint")
            self.note.align_to(self.title, lv.ALIGN.OUT_BOTTOM_MID, 0, 5)
            obj = self.note
        # LVGL 9.x: page replaced with scrollable obj
        self.page = lv.obj(self)
        # Full panel width; the height keeps the original three-quarters-of-
        # the-panel proportion (SOURCE re-derived it with a bottom-button
        # formula on Tab5, which changed the smaller panel's value -- keeping
        # the current-board value outranks matching SOURCE; see the layout
        # seam tests and the Phase 3d report).
        self.page.set_size(HOR_RES, VER_RES * 3 // 4)
        self.page.add_style(styles["page"], 0)
        self.page.set_scrollbar_mode(lv.SCROLLBAR_MODE.OFF)
        self.message = add_label(message, scr=self.page)
        self.page.align_to(obj, lv.ALIGN.OUT_BOTTOM_MID, 0, 0)

        if button_text is not None:
            self.close_button = add_button(scr=self, callback=on_release(self.release))

            self.close_label = add_button_label(self.close_button, button_text)
