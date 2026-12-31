"""Runs a draft interface as the home screen of the regular async GUI"""
import asyncio
import time

import lvgl as lv

import ui
from gui.components.battery import Battery
from gui.components.modal import Modal
from gui.core import update
from gui.decorators import feed_touch


class Home:
    """
    Methods shared by the home screens of the drafts.

    The drafts have their own root object, and MicroPython has no real multiple
    inheritance, so install() copies these onto the class of the draft.
    """

    @staticmethod
    def install(cls):
        for name in (
            "prepare", "dispatch", "result", "set_value", "show_loader", "hide_loader",
            "enter", "leave", "go",
        ):
            setattr(cls, name, getattr(Home, name))
        return cls

    def prepare(self):
        """To be called before the constructor of the draft"""
        self.requests = []
        self.loader = None
        self.visible = False
        self.parked = []

    def dispatch(self, action, **kwargs):
        """Asks the firmware to do something. Ignores double taps."""
        request = (action, kwargs)
        if request not in self.requests:
            self.requests.append(request)

    async def result(self):
        while not self.requests:
            await asyncio.sleep_ms(10)
        return self.requests.pop(0)

    def set_value(self, value):
        """Used by automated tests: same as tapping a menu entry"""
        self.navigate_to(value)

    def go(self, target):
        """Navigation that was not started by a tap: no animation"""
        display = lv.display_get_default()
        theme = display.get_theme()
        animations = self.ui_state.are_animations_enabled
        # may run while screens of the firmware are in use, see show_home()
        display.set_theme(None)
        self.ui_state.are_animations_enabled = False
        try:
            self.navigate_to(target)
        finally:
            self.ui_state.are_animations_enabled = animations
            display.set_theme(theme)

    def show_loader(self, text="Please wait until the process is complete.",
                    title="Processing..."):
        if self.loader is None:
            # on the top layer, the drafts lay out their own children
            self.loader = Modal(lv.display_get_default().get_layer_top())
        self.loader.set_text(title + "\n\n" + text)
        update()
        update()

    def hide_loader(self):
        if self.loader is not None:
            self.loader.delete()
            self.loader = None

    def leave(self):
        """Another screen is about to be shown"""
        self.hide_loader()
        if not self.visible:
            return
        self.visible = False
        # menus and dialogs of the draft live on the top layer and would stay
        # above the next screen
        top = lv.display_get_default().get_layer_top()
        self.parked = []
        for i in range(top.get_child_count()):
            child = top.get_child(i)
            if not child.has_flag(lv.obj.FLAG.HIDDEN):
                child.add_flag(lv.obj.FLAG.HIDDEN)
                self.parked.append(child)

    def enter(self):
        """The home screen is shown again"""
        if self.visible:
            return
        self.visible = True
        for child in self.parked:
            child.remove_flag(lv.obj.FLAG.HIDDEN)
        self.parked = []


def make_gui(base, skin, make_home):
    """
    base is the stock GUI class (or the one with automation for tests),
    make_home builds the root object of the draft.
    """

    class BridgeGUI(base):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.home = None

        def start(self, *args, **kwargs):
            super().start(*args, **kwargs)
            skin.apply()
            # The widgets of the drafts do not mix touches into the randomness
            # of new keys like the ones of the firmware do. Doing it here covers
            # all of them.
            # LVGL only gives the input devices after a known one, and puts a new
            # one first in the list.
            first = lv.indev_create()
            indev = first.get_next()
            while indev is not None:
                # there is no PRESSING event on this level
                for code in (lv.EVENT.PRESSED, lv.EVENT.RELEASED):
                    indev.add_event_cb(lambda event: feed_touch(), code, None)
                indev = indev.get_next()
            first.delete()

        async def update_loop(self, dt):
            """
            The drafts animate whole screens, which takes longer to draw than
            the pause between two updates. Count the drawing as part of the
            pause, but always leave some time for the other tasks.
            """
            while True:
                start = time.ticks_ms()
                update(dt)
                spent = time.ticks_diff(time.ticks_ms(), start)
                await asyncio.sleep_ms(max(2, dt - spent))

        async def load_screen(self, scr):
            ui.started()
            # wait for popups here: nothing may change while one is open
            while self.background is not None:
                await asyncio.sleep_ms(10)
            if self.home is not None:
                if scr is self.home:
                    self.home.enter()
                else:
                    self.home.leave()
                    if self.scr is self.home:
                        # the GUI deletes the screen it replaces, but the
                        # home screen has to stay: give it an empty one
                        lv.screen_load(lv.obj())
            await super().load_screen(scr)

        async def open_popup(self, scr):
            while self.background is not None:
                await asyncio.sleep_ms(10)
            if self.home is not None and self.scr is self.home:
                self.home.leave()
            await super().open_popup(scr)

        def prepare_popups(self):
            """
            Screens are created before they are shown. While the home screen is
            active there is no theme, so requests that arrive from the outside
            (USB) have to turn it on first.
            """
            skin.use_theme()

        def back_home(self, state):
            """A request from the outside is done, show what it changed"""
            if self.scr is self.home:
                lv.display_get_default().set_theme(None)
                self.home.refresh_ui()

        async def show_home(self, state):
            """Shows the home screen and waits until it asks for something"""
            state.battery_pct = Battery.VALUE
            state.is_charging = bool(Battery.CHARGING)
            state.has_battery = Battery.VALUE is not None
            if self.home is None:
                # the draft styles every widget itself
                lv.display_get_default().set_theme(None)
                self.home = make_home(state)
            if self.scr is not self.home:
                await self.load_screen(self.home)
            lv.display_get_default().set_theme(None)
            self.home.refresh_ui()
            return await self.home.result()

    return BridgeGUI
