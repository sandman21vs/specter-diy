import lvgl as lv
from .screen import Screen
from ..common import add_label, add_button_pair
from ..components import styles
from ..decorators import on_release, cb_with_args


class Prompt(Screen):
    def __init__(self, title="Are you sure?", message="Make a choice",
                 confirm_text="Confirm", cancel_text="Cancel", note=None,
                 warning=None, confirm_callback=None, cancel_callback=None):
        super().__init__()
        if warning:
            title = lv.SYMBOL.WARNING + "  " + title
        self.title = add_label(title, scr=self, style="title")
        obj = self.title
        if note is not None:
            self.note = add_label(note, scr=self, style="hint")
            self.note.align_to(self.title, lv.ALIGN.OUT_BOTTOM_MID, 0, 5)
            obj = self.note
        # LVGL 9.x: page replaced with scrollable obj
        self.page = lv.obj(self)
        self.page.set_size(480, 600)
        self.page.add_style(styles["page"], 0)
        self.page.set_scrollbar_mode(lv.SCROLLBAR_MODE.OFF)
        self.message = add_label(message, scr=self.page)
        self.page.align_to(obj, lv.ALIGN.OUT_BOTTOM_MID, 0, 0)

        (self.cancel_button, self.confirm_button) = add_button_pair(
            cancel_text,
            cancel_callback or on_release(cb_with_args(self.set_value, False)),
            confirm_text,
            confirm_callback or on_release(cb_with_args(self.set_value, True)),
            scr=self,
        )

        if warning:
            self.warning = add_label(warning, scr=self, style="warning")
            # LVGL 9 knows the size of a label only after the layout
            self.update_layout()
            # above the buttons, however many lines it takes
            self.warning.set_y(
                self.cancel_button.get_y() - self.warning.get_height() - 20
            )
            # the message scrolls, it must not run into the warning
            self.warning.update_layout()
            space = self.warning.get_y() - 10 - self.page.get_y()
            self.page.set_height(min(self.page.get_height(), space))
