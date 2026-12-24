"""Receive screen: shows addresses for the selected wallet."""
import lvgl as lv
from ..basic.templates.specter_gui_base import t as _tr
from ..basic.ui_consts import (
    theme_color, theme_font, FONT_TITLE_THEME, FONT_TEXT_THEME, FONT_SMALL_THEME, FONT_CAPTION_THEME,
    PAD_MD, PAD_SM, PAD_XS,
    BG_BLACK_HEX, BG_CARD_HEX, BG_ELEVATED_HEX, BG_WARN_HEX,
    WHITE_HEX, GREY_LIGHT_HEX, CYAN_HEX, RED_HEX, ORANGE_HEX, YELLOW_HEX,
)
from ..basic.symbol_lib import BTC_ICONS


# addresses on one page
_COUNT = 5


class ReceiveScreen(lv.obj):
    """Receive addresses for the currently selected wallet."""

    def __init__(self, gui, parent):
        super().__init__(parent)
        self.gui = gui
        # kept by the interface, to come back here from an address
        self._page = gui.address_page

        self.set_size(lv.pct(100), lv.pct(100))
        self.set_style_bg_color(theme_color(BG_BLACK_HEX), 0)
        self.set_style_bg_opa(lv.OPA.COVER, 0)
        self.set_style_border_width(0, 0)
        self.set_style_radius(0, 0)
        self.set_style_pad_all(PAD_MD, 0)

        self.set_layout(lv.LAYOUT.FLEX)
        self.set_flex_flow(lv.FLEX_FLOW.COLUMN)
        self.set_style_pad_row(PAD_SM, 0)

        self._build()

    def _build(self):
        self.clean()
        self._showing_change = self._page["change"]

        wallet = self.gui.specter_state.active_wallet
        wallet_name = wallet.label if wallet else _tr("SCHN_WALLET")

        # Title row with subtle change address toggle
        header = lv.obj(self)
        header.set_size(lv.pct(100), 36)
        header.set_style_bg_opa(lv.OPA.TRANSP, 0)
        header.set_style_border_width(0, 0)
        header.set_style_pad_all(0, 0)

        title = lv.label(header)
        addr_type = (_tr("SCHN_CHANGE_ADDRESSES") if self._showing_change
                     else _tr("SCHN_RECEIVE_ADDRESSES"))
        title.set_text(addr_type)
        title.set_style_text_font(theme_font(FONT_TITLE_THEME), 0)
        title.set_style_text_color(theme_color(WHITE_HEX), 0)
        title.align(lv.ALIGN.LEFT_MID, 0, 0)

        # Toggle button (slightly hidden at top)
        toggle_btn = lv.button(header)
        toggle_btn.set_size(lv.SIZE_CONTENT, 28)
        toggle_btn.set_style_bg_color(theme_color(BG_CARD_HEX), 0)
        toggle_btn.set_style_bg_opa(lv.OPA.COVER, 0)
        toggle_btn.set_style_radius(4, 0)
        toggle_btn.set_style_border_width(0, 0)
        toggle_btn.set_style_shadow_width(0, 0)
        toggle_btn.set_style_pad_all(PAD_XS, 0)
        toggle_btn.align(lv.ALIGN.RIGHT_MID, 0, 0)

        toggle_lbl = lv.label(toggle_btn)
        toggle_text = (_tr("SCHN_RECEIVE") if self._showing_change
                       else _tr("SCHN_CHANGE"))
        toggle_lbl.set_text(toggle_text)
        toggle_lbl.set_style_text_font(theme_font(FONT_CAPTION_THEME), 0)
        toggle_lbl.set_style_text_color(theme_color(GREY_LIGHT_HEX), 0)
        toggle_lbl.center()

        toggle_btn.add_event_cb(self._toggle_change, lv.EVENT.CLICKED, None)

        # Wallet name subtitle
        subtitle = lv.label(self)
        subtitle.set_text(wallet_name)
        subtitle.set_style_text_font(theme_font(FONT_CAPTION_THEME), 0)
        subtitle.set_style_text_color(theme_color(CYAN_HEX), 0)

        # Address list
        if self.gui.specter_state.active_seed is None or wallet is None:
            hint = lv.label(self)
            hint.set_text(_tr("SCHN_NO_SEED_LOADED"))
            hint.set_style_text_font(theme_font(FONT_TEXT_THEME), 0)
            hint.set_style_text_color(theme_color(GREY_LIGHT_HEX), 0)
            return
        start = self._page["start"]
        for idx, addr, is_used in self.gui.specter_state.addresses(
                wallet, self._showing_change, start, _COUNT):
            self._add_address_row(idx, addr, is_used)

        # Specter: the draft has a fixed number of addresses
        pages = lv.obj(self)
        pages.set_size(lv.pct(100), 56)
        pages.set_style_bg_opa(lv.OPA.TRANSP, 0)
        pages.set_style_border_width(0, 0)
        pages.set_style_pad_all(0, 0)
        for symbol, step, side in ((lv.SYMBOL.LEFT, -_COUNT, lv.ALIGN.LEFT_MID),
                                   (lv.SYMBOL.RIGHT, _COUNT, lv.ALIGN.RIGHT_MID)):
            if start + step < 0:
                continue
            btn = lv.button(pages)
            btn.set_size(96, 48)
            btn.align(side, 0, 0)
            btn.set_style_bg_color(theme_color(BG_CARD_HEX), 0)
            btn.set_style_bg_opa(lv.OPA.COVER, 0)
            btn.set_style_radius(8, 0)
            btn.set_style_border_width(0, 0)
            btn.set_style_shadow_width(0, 0)
            lbl = lv.label(btn)
            lbl.set_text(symbol)
            lbl.set_style_text_font(theme_font(FONT_TEXT_THEME), 0)
            lbl.set_style_text_color(theme_color(WHITE_HEX), 0)
            lbl.center()
            btn.add_event_cb(lambda e, s=step: self._turn(s), lv.EVENT.CLICKED, None)

    def _add_address_row(self, index, address, is_used):
        row = lv.button(self)
        row.set_size(lv.pct(100), 48)
        row.set_style_radius(8, 0)
        row.set_style_border_width(0, 0)
        row.set_style_shadow_width(0, 0)

        if is_used:
            row.set_style_bg_color(theme_color(BG_WARN_HEX), 0)  # subtle warning bg
        else:
            row.set_style_bg_color(theme_color(BG_CARD_HEX), 0)
        row.set_style_bg_opa(lv.OPA.COVER, 0)

        row.set_layout(lv.LAYOUT.FLEX)
        row.set_flex_flow(lv.FLEX_FLOW.ROW)
        row.set_flex_align(lv.FLEX_ALIGN.START, lv.FLEX_ALIGN.CENTER, lv.FLEX_ALIGN.CENTER)
        row.set_style_pad_column(PAD_SM, 0)
        row.set_style_pad_left(PAD_SM, 0)

        # Index
        idx_lbl = lv.label(row)
        idx_lbl.set_text("#" + str(index))
        idx_lbl.set_style_text_font(theme_font(FONT_CAPTION_THEME), 0)
        idx_lbl.set_style_text_color(theme_color(GREY_LIGHT_HEX), 0)

        # Address
        addr_lbl = lv.label(row)
        # the start and the end tell addresses apart, all of it is on the next screen
        addr_lbl.set_text(address[:14] + "..." + address[-10:])
        addr_lbl.set_style_text_font(theme_font(FONT_CAPTION_THEME), 0)
        addr_lbl.set_style_text_color(theme_color(WHITE_HEX), 0)
        addr_lbl.set_flex_grow(1)

        # Address reuse warning
        if is_used:
            warn = lv.image(row)
            BTC_ICONS.ALERT(theme_color(YELLOW_HEX)).add_to_parent(warn, zoom=110)

        # Tap to show QR
        row.add_event_cb(lambda e, a=address, i=index: self._show_address_qr(a, i), lv.EVENT.CLICKED, None)

    def _toggle_change(self, e):
        if e.get_code() == lv.EVENT.CLICKED:
            self._page["change"] = not self._showing_change
            self._page["start"] = 0
            self._build()

    def _turn(self, step):
        self._page["start"] += step
        self._build()

    def _show_address_qr(self, address, index):
        self._page["address"] = address
        self._page["index"] = index
        self.gui.show_menu("address_qr")
