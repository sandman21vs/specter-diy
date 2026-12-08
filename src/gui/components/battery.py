import lvgl as lv
from .theme import styles

class Battery(lv.obj):
    VALUE = None
    CHARGING = None
    LEVELS = [
        (95, lv.SYMBOL.BATTERY_FULL,  "00D100"),
        (75, lv.SYMBOL.BATTERY_3,     "00D100"),
        (50, lv.SYMBOL.BATTERY_2,     "FF9A00"),
        (25, lv.SYMBOL.BATTERY_1,     "F10000"),
        (0,  lv.SYMBOL.BATTERY_EMPTY, "F10000"),
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make background transparent in LVGL 9.x
        self.set_style_bg_opa(0, 0)
        self.set_style_border_width(0, 0)
        self.set_style_pad_all(0, 0)
        # LVGL 9 objects scroll by default: keep the icon fixed under touch
        self.remove_flag(lv.obj.FLAG.SCROLLABLE)
        self.remove_flag(lv.obj.FLAG.CLICKABLE)
        self.set_scrollbar_mode(lv.SCROLLBAR_MODE.OFF)
        # Numeric level is the primary indicator: it is anchored to the left
        # of the glyph, so the charge bolt (which sits on the glyph) can never
        # hide how much charge is left (SOURCE's layout, in LVGL 9 idioms).
        self.pct = lv.label(self)
        self.level = lv.label(self)
        self.level.set_recolor(True)
        self.icon = lv.label(self)
        self.charge = lv.label(self)
        # Sized from the on-device measurement at the theme-default
        # montserrat_22 (common.py theme_default_init): level glyph 28px +
        # gap 6px + "100%" 57px = 91px of content. SOURCE's 84px clipped
        # the leading "1" of a full pack ("00%"); the widget is aligned
        # TOP_RIGHT, so the extra width grows left without moving the
        # right edge.
        self.set_size(96, 24)
        # self.bar = lv.bar(self)
        self.update()

    def update(self):
        if self.VALUE is None:
            self.add_flag(lv.obj.FLAG.HIDDEN)
            self.pct.set_text("")
            self.icon.set_text("")
            self.level.set_text("")
            self.charge.set_text("")
            return
        self.remove_flag(lv.obj.FLAG.HIDDEN)
        for v, icon, color in self.LEVELS:
            if self.VALUE >= v:
                if self.CHARGING:
                    self.level.set_text("#00D100 "+icon+"#")
                else:
                    self.level.set_text("#"+color+" "+icon+"#")
                break
        self.icon.set_text(lv.SYMBOL.BATTERY_EMPTY)
        self.pct.set_text("%d%%" % self.VALUE)
        # Glyph group anchored to the widget's top-right (screen.py aligns the
        # widget TOP_RIGHT, so the right edge stays put while the widget grows
        # left); the empty-battery base keeps its overlap with the colored
        # glyph, and the number sits to the left of both.
        self.level.align_to(self, lv.ALIGN.TOP_RIGHT, 0, 0)
        self.icon.align_to(self.level, lv.ALIGN.CENTER, 0, 0)
        self.pct.align_to(self.level, lv.ALIGN.OUT_LEFT_MID, -6, 0)
        if self.CHARGING:
            self.charge.set_text(lv.SYMBOL.CHARGE)
            self.charge.align_to(self.icon, lv.ALIGN.CENTER, 0, 0)
        else:
            self.charge.set_text("")
