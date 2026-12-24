"""Makes the screens of the firmware look like the active draft"""
import lvgl as lv

from gui.components import styles
from gui.screens.menu import Menu
from gui.screens.prompt import Prompt


class Skin:
    def __init__(self, palette):
        """palette() returns a dict of colors, see apply()"""
        self.palette = palette
        self.colors = None

    def install(self):
        """
        Adjusts what styles cannot change. Patches the base classes, so it also
        covers the screens of the apps.
        """
        skin = self

        def after(cls, fn):
            init = cls.__init__

            def patched(self, *args, **kwargs):
                init(self, *args, **kwargs)
                fn(self)

            cls.__init__ = patched

        def menu(scr):
            # rows like in the drafts: text on the left
            for btn in scr.buttons:
                label = btn.get_child(0)
                label.align(lv.ALIGN.LEFT_MID, 20, 0)

        def prompt(scr):
            # the way forward stands out
            scr.confirm_button.set_style_bg_color(skin.colors["primary"], 0)

        after(Menu, menu)
        after(Prompt, prompt)

    def apply(self):
        """Repaints the styles that all firmware screens share"""
        c = self.colors = self.palette()
        disp = lv.display_get_default()
        styles["theme"] = lv.theme_default_init(
            disp, c["primary"], c["neutral"], c["dark"], lv.font_montserrat_22)
        styles["cbg"] = c["background"]
        styles["ctxt"] = c["text"]
        styles["cbtnrel"] = c["button"]
        styles["cbtnpr"] = c["pressed"]
        styles["chl"] = c["button"]
        styles["chint"] = c["neutral"]
        styles["scr"].set_bg_color(c["background"])
        for name in (
            "scr", "btn_label", "btnm", "btnm_pressed", "btnm_checked", "ta",
            "title", "small",
        ):
            styles[name].set_text_color(c["text"])
        styles["btn"].set_bg_color(c["button"])
        styles["btn"].set_radius(c["radius"])
        styles["btn"].set_text_color(c["text"])
        styles["btn"].set_border_width(c["border"])
        styles["btn"].set_border_color(c["primary"])
        styles["btn_pressed"].set_bg_color(c["pressed"])
        styles["btn_pressed"].set_radius(c["radius"])
        styles["btn_pressed"].set_text_color(c["text"])
        styles["btnm_checked"].set_bg_color(c["button"])
        styles["ta_cursor"].set_border_color(c["text"])
        styles["slider_knob"].set_bg_color(c["primary"])
        styles["hint"].set_text_color(c["neutral"])
        styles["warning"].set_text_color(c["warning"])

    def use_theme(self):
        """Firmware screens rely on an LVGL theme, the drafts on having none"""
        lv.display_get_default().set_theme(styles["theme"])
