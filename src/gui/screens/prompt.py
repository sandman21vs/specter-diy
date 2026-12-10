import lvgl as lv
from .screen import Screen
from ..common import add_label, add_button_pair, HOR_RES
from ..components import styles
from ..decorators import on_release, cb_with_args


class Prompt(Screen):
    def __init__(self, title="Are you sure?", message="Make a choice",
                 confirm_text="Confirm", cancel_text="Cancel", note=None,
                 warning=None, confirm_callback=None, cancel_callback=None):
        super().__init__()
        self.title = add_label(title, scr=self, style="title")
        obj = self.title
        if note is not None:
            self.note = add_label(note, scr=self, style="hint")
            self.note.align_to(self.title, lv.ALIGN.OUT_BOTTOM_MID, 0, 5)
            obj = self.note
        # LVGL 9.x: page replaced with scrollable obj
        self.page = lv.obj(self)
        # Full panel width; the fixed height is a design choice SOURCE kept
        # fixed at 720x1280 too (unlike Alert's page, which it re-derived).
        self.page.set_size(HOR_RES, 600)
        self.page.add_style(styles["page"], 0)
        self.page.set_scrollbar_mode(lv.SCROLLBAR_MODE.OFF)
        self.message = add_label(message, scr=self.page)
        self.page.align_to(obj, lv.ALIGN.OUT_BOTTOM_MID, 0, 0)
        # Initialize an empty icon label. It will display nothing until a symbol is set.
        self.icon = lv.label(self)
        self.icon.set_text("")

        (self.cancel_button, self.confirm_button) = add_button_pair(
            cancel_text,
            cancel_callback or on_release(cb_with_args(self.set_value, False)),
            confirm_text,
            confirm_callback or on_release(cb_with_args(self.set_value, True)),
            scr=self,
        )

        if warning:
            self.warning = add_label(warning, scr=self, style="warning")
            # Display warning symbol in the icon label
            self.icon.set_text(lv.SYMBOL.WARNING)

            # Align warning text
            # LVGL9: read-backs during construction return pre-layout values
            # -- warning.get_width() read back 0, centering the label on its
            # own left edge (x = panel_width // 2, overflowing the panel).
            # Resolve layout first (the idiom settings.py / qr.py / modal.py
            # already use).
            self.warning.update_layout()
            self.cancel_button.update_layout()
            y_pos = self.cancel_button.get_y() - 60 # above the buttons
            x_pos = self.get_width() // 2 - self.warning.get_width() // 2 # in the center of the prompt
            self.warning.set_pos(x_pos, y_pos)

            # Align warning icon to the left of the title
            self.icon.align_to(self.title, lv.ALIGN.LEFT_MID, 90, 0)
            self.icon.update_layout()
