/**
 * @file modtab5board.c
 * @brief MicroPython bindings for the M5Stack Tab5 board (tab5board module).
 *
 * Diagnostics and app-side expander access only: panel size, backlight, panel
 * on/off, the primary touch point, register-pointer I2C on the shared bus and
 * the radio power cut. Display/touch init is NOT here -- the Phase 2C LVGL
 * component's HAL drives tab5board_display_init()/tab5board_touch_init() from
 * C. Mirrors the modp4board.c style.
 */

#include "board_config.h"
#include "esp_err.h"
#include "py/obj.h"
#include "py/runtime.h"
#include "tab5board.h"

static void check(esp_err_t err, const char *what) {
    if (err != ESP_OK) {
        mp_raise_msg_varg(&mp_type_OSError, MP_ERROR_TEXT("%s: %s"), what,
            esp_err_to_name(err));
    }
}

static mp_obj_t tab5board_board_name(void) {
    return mp_obj_new_str_from_cstr(TAB5BOARD_NAME);
}
static MP_DEFINE_CONST_FUN_OBJ_0(tab5board_board_name_obj, tab5board_board_name);

static mp_obj_t tab5board_size(void) {
    mp_obj_t items[2] = {
        MP_OBJ_NEW_SMALL_INT(TAB5BOARD_LCD_WIDTH),
        MP_OBJ_NEW_SMALL_INT(TAB5BOARD_LCD_HEIGHT),
    };
    return mp_obj_new_tuple(2, items);
}
static MP_DEFINE_CONST_FUN_OBJ_0(tab5board_size_obj, tab5board_size);

static mp_obj_t tab5board_backlight_fn(mp_obj_t percent_in) {
    mp_int_t percent = mp_obj_get_int(percent_in);
    if (percent < 0 || percent > 100) {
        mp_raise_ValueError(MP_ERROR_TEXT("backlight must be 0..100"));
    }
    check(tab5board_backlight((uint32_t)percent), "backlight");
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(tab5board_backlight_obj, tab5board_backlight_fn);

static mp_obj_t tab5board_display_fn(mp_obj_t on_in) {
    check(tab5board_display_enabled(mp_obj_is_true(on_in)), "display");
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(tab5board_display_obj, tab5board_display_fn);

/* touch() -> (pressed, x, y): the primary point state, for diagnostics. The
 * ST TDDI reports x in 0..719 and y in 0..1279, 1:1 with the panel. */
static mp_obj_t tab5board_touch_fn(void) {
    tab5board_touch_point_t point = { 0 };
    esp_err_t err = tab5board_touch_read(&point);
    if (err != ESP_OK) {
        mp_raise_msg(&mp_type_OSError, MP_ERROR_TEXT("touch not initialised"));
    }
    mp_obj_t items[3] = {
        mp_obj_new_bool(point.pressed),
        MP_OBJ_NEW_SMALL_INT(point.x),
        MP_OBJ_NEW_SMALL_INT(point.y),
    };
    return mp_obj_new_tuple(3, items);
}
static MP_DEFINE_CONST_FUN_OBJ_0(tab5board_touch_obj, tab5board_touch_fn);

static mp_obj_t tab5board_touch_address_fn(void) {
    return MP_OBJ_NEW_SMALL_INT(tab5board_touch_address());
}
static MP_DEFINE_CONST_FUN_OBJ_0(tab5board_touch_address_obj,
    tab5board_touch_address_fn);

static mp_obj_t tab5board_radio_off_fn(void) {
    check(tab5board_radio_off(), "radio");
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_0(tab5board_radio_off_obj, tab5board_radio_off_fn);

/* --- Shared I2C0 register-pointer access (INA226, PI4IOE expanders, ...) ---
 * The Tab5 owns I2C0 (tab5board_i2c); machine.I2C(0) cannot coexist with the
 * new master driver, so raw reads/writes go through here. 8-bit register
 * pointer, ported from the standalone port's display_i2c_read/write. */

static uint8_t i2c_address(mp_obj_t address_in) {
    mp_int_t address = mp_obj_get_int(address_in);
    if (address < 0x08 || address > 0x77) {
        mp_raise_ValueError(MP_ERROR_TEXT("i2c address out of range"));
    }
    return (uint8_t)address;
}

static uint8_t i2c_register(mp_obj_t reg_in) {
    mp_int_t reg = mp_obj_get_int(reg_in);
    if (reg < 0 || reg > 0xFF) {
        mp_raise_ValueError(MP_ERROR_TEXT("i2c register out of range"));
    }
    return (uint8_t)reg;
}

/* i2c_read(addr, reg, len) -> bytes. 8-bit register pointer read. */
static mp_obj_t tab5board_i2c_read_fn(mp_obj_t addr_obj, mp_obj_t reg_obj,
    mp_obj_t len_obj) {
    uint8_t addr = i2c_address(addr_obj);
    uint8_t reg = i2c_register(reg_obj);
    int len = (int)mp_obj_get_int(len_obj);
    if (len < 1 || len > 16) {
        mp_raise_ValueError(MP_ERROR_TEXT("len must be 1..16"));
    }
    uint8_t buf[16];
    esp_err_t err = tab5board_i2c_read(addr, reg, buf, (size_t)len);
    if (err != ESP_OK) {
        mp_raise_msg(&mp_type_OSError, MP_ERROR_TEXT("i2c read failed"));
    }
    return mp_obj_new_bytes(buf, (size_t)len);
}
static MP_DEFINE_CONST_FUN_OBJ_3(tab5board_i2c_read_obj, tab5board_i2c_read_fn);

/* i2c_write(addr, reg, data) -> None. 8-bit register-pointer write. */
static mp_obj_t tab5board_i2c_write_fn(mp_obj_t addr_obj, mp_obj_t reg_obj,
    mp_obj_t data_obj) {
    uint8_t addr = i2c_address(addr_obj);
    uint8_t reg = i2c_register(reg_obj);
    mp_buffer_info_t bufinfo;
    mp_get_buffer_raise(data_obj, &bufinfo, MP_BUFFER_READ);
    int len = (int)bufinfo.len;
    if (len < 0 || len > 32) {
        mp_raise_ValueError(MP_ERROR_TEXT("len must be 0..32"));
    }
    esp_err_t err = tab5board_i2c_write(addr, reg,
        (const uint8_t *)bufinfo.buf, (size_t)len);
    if (err != ESP_OK) {
        mp_raise_msg(&mp_type_OSError, MP_ERROR_TEXT("i2c write failed"));
    }
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_3(tab5board_i2c_write_obj,
    tab5board_i2c_write_fn);

/****************************** MODULE ******************************/

static const mp_rom_map_elem_t tab5board_module_globals_table[] = {
    { MP_ROM_QSTR(MP_QSTR___name__),       MP_ROM_QSTR(MP_QSTR_tab5board) },
    { MP_ROM_QSTR(MP_QSTR_board_name),     MP_ROM_PTR(&tab5board_board_name_obj) },
    { MP_ROM_QSTR(MP_QSTR_size),           MP_ROM_PTR(&tab5board_size_obj) },
    { MP_ROM_QSTR(MP_QSTR_backlight),      MP_ROM_PTR(&tab5board_backlight_obj) },
    { MP_ROM_QSTR(MP_QSTR_display),        MP_ROM_PTR(&tab5board_display_obj) },
    { MP_ROM_QSTR(MP_QSTR_touch),          MP_ROM_PTR(&tab5board_touch_obj) },
    { MP_ROM_QSTR(MP_QSTR_touch_address),  MP_ROM_PTR(&tab5board_touch_address_obj) },
    { MP_ROM_QSTR(MP_QSTR_i2c_read),       MP_ROM_PTR(&tab5board_i2c_read_obj) },
    { MP_ROM_QSTR(MP_QSTR_i2c_write),      MP_ROM_PTR(&tab5board_i2c_write_obj) },
    { MP_ROM_QSTR(MP_QSTR_radio_off),      MP_ROM_PTR(&tab5board_radio_off_obj) },
};
static MP_DEFINE_CONST_DICT(tab5board_module_globals, tab5board_module_globals_table);

const mp_obj_module_t tab5board_user_cmodule = {
    .base = { &mp_type_module },
    .globals = (mp_obj_dict_t *)&tab5board_module_globals,
};

MP_REGISTER_MODULE(MP_QSTR_tab5board, tab5board_user_cmodule);