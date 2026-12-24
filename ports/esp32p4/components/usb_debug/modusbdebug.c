/**
 * @file modusbdebug.c
 * @brief `_usbdebug`: what the debug server in debug/usbdebug.py needs from C.
 *
 * Only in builds with CONFIG_SPECTER_USB_DEBUG, see idf_components/usb_debug.
 */
#include "sdkconfig.h"

#if CONFIG_SPECTER_USB_DEBUG

#include <string.h>

#include "board_config.h"
#include "driver/uart.h"
#include "esp_heap_caps.h"
#include "hal/uart_hal.h"
#include "miniz.h"
#include "p4board.h"
#include "py/objstr.h"
#include "py/runtime.h"
#include "usb_debug.h"

/* tools/build.sh looks for this text in the image and refuses to package it. */
static const char marker[] __attribute__((used)) = "SPECTER-USB-DEBUG-BUILD";

/* The UART macros of the IDF expect this name when used outside of the driver,
 * same as in uart.c of MicroPython. */
static uint8_t __DECLARE_RCC_ATOMIC_ENV __attribute__((unused));

static int32_t touch_x, touch_y;
static bool touch_pressed, touch_active, touch_seen;

bool usb_debug_touch(int32_t *x, int32_t *y, bool *pressed) {
    if (!touch_active) {
        return false;
    }
    *x = touch_x;
    *y = touch_y;
    *pressed = touch_pressed;
    touch_seen = true;
    if (!touch_pressed) {
        /* the release was delivered, the panel is in charge again */
        touch_active = false;
    }
    return true;
}

void usb_debug_poll(uint32_t update_us) {
    static bool busy;
    if (busy) {
        /* the server itself drew a frame */
        return;
    }
    busy = true;
    nlr_buf_t nlr;
    if (nlr_push(&nlr) == 0) {
        mp_obj_t server = mp_import_name(MP_QSTR_usbdebug, mp_const_none, MP_OBJ_NEW_SMALL_INT(0));
        mp_call_function_1(mp_load_attr(server, MP_QSTR_poll), mp_obj_new_int_from_uint(update_us));
        nlr_pop();
        busy = false;
    } else {
        busy = false;
        nlr_jump(nlr.ret_val);
    }
}

/* touch(x, y, pressed) */
static mp_obj_t usbdebug_touch(mp_obj_t x, mp_obj_t y, mp_obj_t pressed) {
    touch_x = mp_obj_get_int(x);
    touch_y = mp_obj_get_int(y);
    touch_pressed = mp_obj_is_true(pressed);
    touch_seen = false;
    touch_active = true;
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_3(usbdebug_touch_obj, usbdebug_touch);

/* touch_seen(): LVGL has read the last state that was set */
static mp_obj_t usbdebug_touch_seen(void) {
    return mp_obj_new_bool(touch_seen);
}
static MP_DEFINE_CONST_FUN_OBJ_0(usbdebug_touch_seen_obj, usbdebug_touch_seen);

typedef struct {
    uint8_t *data;
    size_t size;
    size_t capacity;
} sink_t;

static mz_bool sink_put(const void *data, int size, void *user) {
    sink_t *sink = user;
    if (sink->size + size > sink->capacity) {
        return MZ_FALSE;
    }
    memcpy(sink->data + sink->size, data, size);
    sink->size += size;
    return MZ_TRUE;
}

/* capture() -> (width, height, zlib stream of RGB565 little endian): the frame
 * that is on the panel. */
static mp_obj_t usbdebug_capture(void) {
    const uint16_t *frame = p4board_visible_framebuffer();
    if (!frame) {
        mp_raise_msg(&mp_type_RuntimeError, MP_ERROR_TEXT("no frame on the panel"));
    }
    size_t raw = (size_t)P4BOARD_LCD_WIDTH * P4BOARD_LCD_HEIGHT * sizeof(uint16_t);
    sink_t sink = { .capacity = raw + 4096 };
    sink.data = heap_caps_malloc(sink.capacity, MALLOC_CAP_SPIRAM);
    tdefl_compressor *deflate = heap_caps_malloc(sizeof(*deflate), MALLOC_CAP_SPIRAM);
    bool ok = sink.data && deflate
        && tdefl_init(deflate, sink_put, &sink,
            TDEFL_WRITE_ZLIB_HEADER | TDEFL_GREEDY_PARSING_FLAG | 4) == TDEFL_STATUS_OKAY
        && tdefl_compress_buffer(deflate, frame, raw, TDEFL_FINISH) == TDEFL_STATUS_DONE;
    heap_caps_free(deflate);
    mp_obj_t data = mp_const_none;
    if (ok) {
        data = mp_obj_new_bytes(sink.data, sink.size);
    }
    heap_caps_free(sink.data);
    if (!ok) {
        mp_raise_msg(&mp_type_RuntimeError, MP_ERROR_TEXT("capture failed"));
    }
    mp_obj_t items[3] = {
        MP_OBJ_NEW_SMALL_INT(P4BOARD_LCD_WIDTH),
        MP_OBJ_NEW_SMALL_INT(P4BOARD_LCD_HEIGHT),
        data,
    };
    return mp_obj_new_tuple(3, items);
}
static MP_DEFINE_CONST_FUN_OBJ_0(usbdebug_capture_obj, usbdebug_capture);

/* baudrate(n): speed of the UART that carries the REPL */
static mp_obj_t usbdebug_baudrate(mp_obj_t baud) {
    uart_hal_context_t hal = { .dev = UART_LL_GET_HW(0) };
    soc_module_clk_t clock;
    uint32_t frequency;
    uart_hal_get_sclk(&hal, &clock);
    if (uart_get_sclk_freq(clock, &frequency) != ESP_OK) {
        mp_raise_msg(&mp_type_RuntimeError, MP_ERROR_TEXT("unknown UART clock"));
    }
    while (!uart_hal_is_tx_idle(&hal)) {
    }
    uart_hal_set_baudrate(&hal, mp_obj_get_int(baud), frequency);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(usbdebug_baudrate_obj, usbdebug_baudrate);

static mp_obj_t usbdebug_marker(void) {
    return mp_obj_new_str(marker, sizeof(marker) - 1);
}
static MP_DEFINE_CONST_FUN_OBJ_0(usbdebug_marker_obj, usbdebug_marker);

static const mp_rom_map_elem_t usbdebug_globals_table[] = {
    { MP_ROM_QSTR(MP_QSTR___name__),   MP_ROM_QSTR(MP_QSTR__usbdebug) },
    { MP_ROM_QSTR(MP_QSTR_touch),      MP_ROM_PTR(&usbdebug_touch_obj) },
    { MP_ROM_QSTR(MP_QSTR_touch_seen), MP_ROM_PTR(&usbdebug_touch_seen_obj) },
    { MP_ROM_QSTR(MP_QSTR_capture),    MP_ROM_PTR(&usbdebug_capture_obj) },
    { MP_ROM_QSTR(MP_QSTR_baudrate),   MP_ROM_PTR(&usbdebug_baudrate_obj) },
    { MP_ROM_QSTR(MP_QSTR_marker),     MP_ROM_PTR(&usbdebug_marker_obj) },
};
static MP_DEFINE_CONST_DICT(usbdebug_globals, usbdebug_globals_table);

const mp_obj_module_t usbdebug_user_cmodule = {
    .base = { &mp_type_module },
    .globals = (mp_obj_dict_t *)&usbdebug_globals,
};
MP_REGISTER_MODULE(MP_QSTR__usbdebug, usbdebug_user_cmodule);

#endif  // CONFIG_SPECTER_USB_DEBUG
