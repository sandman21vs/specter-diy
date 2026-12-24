"""Address QR display screen — shows address as QR code with copy option."""
import lvgl as lv
import lvqr
from gui.common import format_addr
from ..basic.templates.specter_gui_base import t as _tr
from ..basic.ui_consts import (
    theme_color, theme_font, FONT_TITLE_THEME, FONT_TEXT_THEME, FONT_SMALL_THEME, FONT_CAPTION_THEME,
    PAD_MD, PAD_SM, PAD_LG,
    BG_BLACK_HEX, BG_CARD_HEX,
    WHITE_HEX, BLACK_HEX, GREY_LIGHT_HEX, CYAN_HEX,
)
from ..basic.symbol_lib import BTC_ICONS


class AddressQRScreen(lv.obj):
    """Display a Bitcoin address as QR code (real one, from the wallet)."""

    def __init__(self, gui, parent):
        super().__init__(parent)
        self.gui = gui

        self.set_size(lv.pct(100), lv.pct(100))
        self.set_style_bg_color(theme_color(BG_BLACK_HEX), 0)
        self.set_style_bg_opa(lv.OPA.COVER, 0)
        self.set_style_border_width(0, 0)
        self.set_style_radius(0, 0)
        self.set_style_pad_all(PAD_MD, 0)

        self.set_layout(lv.LAYOUT.FLEX)
        self.set_flex_flow(lv.FLEX_FLOW.COLUMN)
        self.set_flex_align(lv.FLEX_ALIGN.CENTER, lv.FLEX_ALIGN.CENTER, lv.FLEX_ALIGN.CENTER)
        self.set_style_pad_row(PAD_LG, 0)

        title = lv.label(self)
        page = gui.address_page
        address = page["address"]
        title.set_text("%s #%d" % (
            _tr("SCHN_CHANGE_ADDRESSES" if page["change"] else "SCHN_RECEIVE_ADDRESS"),
            page["index"]))
        title.set_style_text_font(theme_font(FONT_TITLE_THEME), 0)
        title.set_style_text_color(theme_color(WHITE_HEX), 0)

        # QR code
        qr_box = lv.obj(self)
        qr_box.set_size(320, 320)
        qr_box.set_style_bg_color(lv.color_hex(0xFFFFFF), 0)
        qr_box.set_style_bg_opa(lv.OPA.COVER, 0)
        qr_box.set_style_radius(12, 0)
        qr_box.set_style_border_width(0, 0)

        qr_box.set_style_pad_all(0, 0)
        qr_box.set_scrollbar_mode(lv.SCROLLBAR_MODE.OFF)
        qr = lvqr.QRCode(qr_box)
        qr.set_size(280)
        qr.set_text("bitcoin:" + address)
        qr.center()

        # Address text
        addr = lv.label(self)
        addr.set_text(format_addr(address, words=4))
        addr.set_style_text_font(lv.font_roboto_mono_22, 0)
        addr.set_style_text_color(theme_color(CYAN_HEX), 0)
        addr.set_width(lv.pct(90))
        addr.set_style_text_align(lv.TEXT_ALIGN.CENTER, 0)

        # Wallet info
        wallet = gui.specter_state.active_wallet
        if wallet:
            w_lbl = lv.label(self)
            w_lbl.set_text(wallet.label)
            w_lbl.set_style_text_font(theme_font(FONT_CAPTION_THEME), 0)
            w_lbl.set_style_text_color(theme_color(GREY_LIGHT_HEX), 0)
