import lvgl as lv
from .screen import Screen
from ..common import add_label, add_button, styles
from ..decorators import on_release, cb_with_args

# Most pixels a wrapped title may push the buttons down by
MAX_TITLE_EXTRA = 240


class Menu(Screen):
    def __init__(
        self, buttons=[], title="What do you want to do?", note=None, y0=60, last=None
    ):
        super().__init__()
        y = y0
        self.title = add_label(title, style="title", scr=self)
        if note is not None:
            self.note = add_label(note, style="hint", scr=self)
            self.note.align_to(self.title, lv.ALIGN.OUT_BOTTOM_MID, 0, 5)
            y += self.note.get_height()
        # A long title, e.g. with a wallet name in it, wraps: move the page
        # down by the extra lines, but always leave room for the buttons.
        self.update_layout()
        font = self.title.get_style_text_font(lv.PART.MAIN)
        y += min(self.title.get_height() - font.get_line_height(), MAX_TITLE_EXTRA)
        # LVGL 9.x: page replaced with scrollable obj
        self.page = lv.obj(self)
        self.page.add_style(styles["page"], 0)
        self.page.set_scrollbar_mode(lv.SCROLLBAR_MODE.OFF)
        h = 800 - y - 20
        self.page.set_size(480, h)
        self.page.set_y(y)
        y = 0
        self.buttons = []
        self.button_styles = []
        # value, text, enable, color
        for value, text, *args in buttons:
            if text is not None:
                if value is not None:
                    enable = len(args) == 0 or args[0]
                    if enable:
                        cb = on_release(cb_with_args(self.set_value, value))
                    else:
                        cb = None
                    btn = add_button(text, cb, y=y, scr=self.page)
                    if not enable:
                        btn.add_state(lv.STATE.DISABLED)
                    # color (LVGL 9.x style)
                    if len(args) > 1:
                        color = args[1]
                        style = lv.style_t()
                        style.init()
                        style.set_bg_color(lv.color_hex(color))
                        btn.add_style(style, 0)
                        self.button_styles.append(style)

                    self.buttons.append(btn)
                    y += 85
                else:
                    add_label(text.upper(), y=y + 10, style="hint", scr=self.page)
                    y += 45
            else:
                y += 40
        if last is not None:
            self.add_back_button(*last)
            self.page.set_height(h - 100)

    def add_back_button(self, value, text=None):
        if text is None:
            text = lv.SYMBOL.LEFT + " Back"
        add_button(text, on_release(cb_with_args(self.set_value, value)), scr=self)
