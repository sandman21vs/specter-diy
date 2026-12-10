/**
 * @file tab5board.h
 * @brief Board support surface for the M5Stack Tab5, exposed to the LVGL
 * component (Phase 2C) and the MicroPython module.
 *
 * LVGL-free by design: the display layer hands out the panel's two scanout
 * framebuffers and a synchronized present (swap) API, the touch layer returns
 * the primary point state, and the I2C layer lends out the shared bus with
 * register-pointer reads/writes. Mirrors the p4board component model.
 */

#ifndef TAB5BOARD_H
#define TAB5BOARD_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "esp_err.h"

/* Display ---------------------------------------------------------------- */

esp_err_t tab5board_display_init(void);
void tab5board_display_deinit(void);

/* Backlight percent (0..100); 0 turns the panel backlight off. */
esp_err_t tab5board_backlight(uint32_t percent);

/* Panel DISPON/DISPOFF (does not touch the backlight). */
esp_err_t tab5board_display_enabled(bool enabled);

/*
 * The panel's two RGB565 scanout framebuffers, allocated by the esp_lcd DPI
 * driver in PSRAM. LVGL renders into them directly (DIRECT mode); between
 * present_begin() and present_finish() the previously scanned buffer must not
 * be written.
 */
esp_err_t tab5board_framebuffers(uint16_t **fb0, uint16_t **fb1);

/*
 * Present a whole framebuffer. present_begin() asks for the swap and returns;
 * present_finish() waits until the previous scanout buffer is off-screen.
 * present_framebuffer() does both synchronously.
 */
esp_err_t tab5board_present_begin(const uint16_t *framebuffer);
esp_err_t tab5board_present_finish(void);
esp_err_t tab5board_present_framebuffer(const uint16_t *framebuffer);

/* Touch ------------------------------------------------------------------ */

/*
 * Primary touch point. x is 0..TAB5BOARD_LCD_WIDTH-1 (0..719) and y is
 * 0..TAB5BOARD_LCD_HEIGHT-1 (0..1279); the ST TDDI reports them 1:1 with the
 * panel (no swap/mirror/rotation).
 */
typedef struct {
    uint16_t x;
    uint16_t y;
    bool pressed;
} tab5board_touch_point_t;

esp_err_t tab5board_touch_init(void);

/*
 * Read the primary point. Read failures are absorbed internally: a transient
 * glitch repeats the last good sample and, after
 * TAB5BOARD_TOUCH_MAX_FAILED_SAMPLES consecutive dead samples, a stale press
 * is force-released (rate-limited warning). Returns ESP_OK with the effective
 * state once initialized, ESP_ERR_INVALID_STATE otherwise.
 */
esp_err_t tab5board_touch_read(tab5board_touch_point_t *point);

/* The ST TDDI I2C address (0x55), for diagnostics. */
uint8_t tab5board_touch_address(void);

/* I2C0 shared bus -------------------------------------------------------- */

/* Create the shared I2C0 master bus (idempotent). */
esp_err_t tab5board_i2c_init(void);

/*
 * The shared bus handle, returned as void* so callers do not need the I2C
 * driver header just to pass it on. NULL until tab5board_i2c_init() succeeded.
 */
void *tab5board_i2c_bus(void);

/*
 * Register-pointer transactions on the shared bus (8-bit register pointer,
 * then read/write), for the INA226 fuel gauge, the PI4IOE expanders and any
 * other device on GPIO 31/32. They ensure the bus exists, so they work
 * regardless of init order.
 */
esp_err_t tab5board_i2c_read(uint8_t address, uint8_t reg, uint8_t *data,
    size_t size);
esp_err_t tab5board_i2c_write(uint8_t address, uint8_t reg,
    const uint8_t *data, size_t size);

/* Release the transient device handle used by the register-pointer API. */
void tab5board_i2c_release(void);

/* IO expander / radio ---------------------------------------------------- */

/*
 * Chip-reset and configure the 0x43 PI4IOE expander and sequence the ST7121
 * LCD_RST line (drive low 10 ms push-pull, release via input + pull-up). Must
 * run before the DSI bus is created; tab5board_display_init() calls it.
 */
esp_err_t tab5board_expander_init(void);

/*
 * Power off the ESP32-C6 radio: read-modify-write clears PIOE2 (0x44) output
 * latch register 0x05 bit 0 (WLAN_PWR_EN, active-high). The Python-side
 * equivalent of the standalone port's wlan.disable().
 */
esp_err_t tab5board_radio_off(void);

/* Startup ---------------------------------------------------------------- */

/*
 * MICROPY_BOARD_STARTUP: clears the rev-3 DBUS/IBUS bus timeout (PSRAM at
 * 200 MHz) then runs the port's default boardctrl_startup(). No-op on
 * v0.x/v1.x silicon.
 */
void tab5board_startup(void);

#endif  // TAB5BOARD_H