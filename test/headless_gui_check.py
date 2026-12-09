"""Headless GUI geometry check (standalone; not part of `make test`).

The unix suite has no display init, so screen-construction bugs like the
Tab5 details-toggle overlap are invisible to it: LVGL9's get_x/get_y/
get_width/get_height read back PRE-resize layout values right after a
set_pos/set_size, so transaction.py's page2 (which copied page's geometry)
was stranded at the Prompt-era geometry -- 40px higher and shorter than
page -- and its transparent background let the toggle row show through
under the details text (user-reported 2026-12-09, fixed by setting the
same explicit values on page2).

This script initializes the SDL dummy display, builds the TransactionScreen
in both enable_inputs flavors, and checks:

  1. page2 geometry == page geometry after a layout pass;
  2. toggle_details() leaves exactly one page visible in each switch state.

Run (CWD=test/):
  SDL_VIDEODRIVER=dummy ../bin/micropython_unix headless_gui_check.py

Exit code 0 = PASS, 1 = FAIL. Suite integration would need
SDL_VIDEODRIVER=dummy on the make test target plus a skip-capable display
init -- flagged for the PR, maintainer's call.
"""

import sys

sys.path.append('../src')
sys.path.append('../f469-disco/libs/common')
sys.path.append('../f469-disco/libs/common/embit/src')
sys.path.append('../f469-disco/libs/unix')
sys.path.append('../f469-disco/usermods/udisplay_f469/display_unixport')

from gui.core import init, update

init(blocking=True, dark=True)

import lvgl as lv
from gui.screens.transaction import TransactionScreen


def mk_meta(enable_sighash):
    sighash = "SIGHASH_ALL" if enable_sighash else ""
    return {
        "inputs": [{"value": 100000, "change": False, "sighash": sighash,
                    "sequence": 0xFFFFFFFF, "asset": "BTC", "label": ""}],
        "outputs": [{"value": 90000, "change": False, "asset": "BTC",
                     "label": "Wallet", "address": "bcrt1qrpqxy", "warnings": []}],
        "fee": 10000,
        "tx_version": 2,
        "locktime": 0,
    }


def geom(o):
    return (o.get_x(), o.get_y(), o.get_width(), o.get_height())


failures = []
for enable in (False, True):
    scr = TransactionScreen("T", mk_meta(enable))
    update()  # one layout pass, as the running app does
    pg, p2 = geom(scr.page), geom(scr.page2)
    if pg != p2:
        failures.append(
            "enable=%s: page2 %r != page %r (stale-geometry overlap)" % (enable, p2, pg)
        )
    # simulate a press: flip the state, then run the handler the event fires
    if scr.details_sw.has_state(lv.STATE.CHECKED):
        scr.details_sw.remove_state(lv.STATE.CHECKED)
    else:
        scr.details_sw.add_state(lv.STATE.CHECKED)
    scr.toggle_details()
    checked = scr.details_sw.has_state(lv.STATE.CHECKED)
    page_hidden = scr.page.has_flag(lv.obj.FLAG.HIDDEN)
    page2_hidden = scr.page2.has_flag(lv.obj.FLAG.HIDDEN)
    if checked and not (page_hidden and not page2_hidden):
        failures.append(
            "enable=%s: CHECKED but page_hidden=%s page2_hidden=%s"
            % (enable, page_hidden, page2_hidden)
        )
    if not checked and not (not page_hidden and page2_hidden):
        failures.append(
            "enable=%s: unchecked but page_hidden=%s page2_hidden=%s"
            % (enable, page_hidden, page2_hidden)
        )

if failures:
    for f in failures:
        print("FAIL:", f)
    sys.exit(1)
print("HEADLESS_GUI_CHECK PASS")