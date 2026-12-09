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
    update()
    update()
    update()  # let the layout converge, as the running app's refresh loop does
    pg, p2 = geom(scr.page), geom(scr.page2)
    if pg != p2:
        failures.append(
            "enable=%s: page2 %r != page %r (stale-geometry overlap)" % (enable, p2, pg)
        )
    # The details-toggle overlap the user reported: page2's own labels must
    # not overlap each other. Pre-fix, the OUTPUTS header was placed with a
    # pre-layout get_y() read-back (y=55, on top of the INPUTS header) and
    # its output cascade landed on the input rows.
    boxes = []

    def collect(o):
        try:
            n = o.get_child_count()
        except Exception:
            return
        for i in range(n):
            k = o.get_child(i)
            try:
                t = str(k.get_text())[:24]
            except Exception:
                t = ""
            boxes.append((k.get_x(), k.get_y(), k.get_width(), k.get_height(), t))
            collect(k)

    collect(scr.page2)
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            ax, ay, aw, ah, at = boxes[i]
            bx, by, bw, bh, bt = boxes[j]
            if ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah:
                failures.append(
                    "enable=%s: page2 labels overlap: %r@(%d,%d,%d,%d) vs %r@(%d,%d,%d,%d)"
                    % (enable, at, ax, ay, aw, ah, bt, bx, by, bw, bh)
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

# Prompt(warning=...) placement: the NFC/memory-card confirmations. Pre-fix,
# warning.get_width() read back 0 (centering the label on its own left edge,
# off-panel) and the icon's align_to never resolved (stuck at (0,0)).
from gui.screens.prompt import Prompt

p = Prompt("Delete unreadable data?", "The card holds data.",
           warning="Irreversibly delete the data on the card")
update()
update()
update()
wx, wy, ww, wh = geom(p.warning)
if wx < 0 or wx + ww > p.get_width():
    failures.append(
        "warning label off-panel: x=%d w=%d panel=%d" % (wx, ww, p.get_width())
    )
if wy >= p.cancel_button.get_y():
    failures.append("warning not above the buttons: y=%d button_y=%d" % (wy, p.cancel_button.get_y()))
if p.icon.get_x() != p.title.get_x() + 90:
    failures.append(
        "warning icon not beside the title: icon_x=%d expected=%d"
        % (p.icon.get_x(), p.title.get_x() + 90)
    )

if failures:
    for f in failures:
        print("FAIL:", f)
    sys.exit(1)
print("HEADLESS_GUI_CHECK PASS")