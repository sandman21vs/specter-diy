/**
 * @file lv_tab5_hal.c
 * @brief LVGL bound to the tab5board panel and ST TDDI touch.
 *
 * Modelled on lv_p4_hal.c, which does the same for the Waveshare P4 board.
 *
 * LVGL draws in DIRECT mode into the panel's two RGB565 framebuffers: only the
 * areas that changed are rendered, and LVGL itself copies those areas into the
 * other buffer before the next frame (refr_sync_areas). The buffer swap is
 * asynchronous -- the flush only requests the swap and returns -- and the wait
 * for the end of scanout happens in flush_wait_cb, which LVGL calls before
 * writing to the buffer that was on screen again. This way the CPU never
 * writes to the buffer the DPI is scanning, and the app is not blocked
 * waiting for the panel.
 */

#include "lv_tab5_hal.h"

#include "board_config.h"
#include "esp_log.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "lv_conf.h"
#include "lvgl.h"
#include "tab5board.h"

static const char *TAG = "lv-tab5";
static bool flush_error_reported;
static bool invalid_area_reported;
static uint16_t *lvgl_framebuffers[2];
static lv_tab5_stats_t stats;

void lv_tab5_stats(lv_tab5_stats_t *out, bool reset) {
    if (out) {
        *out = stats;
    }
    if (reset) {
        stats = (lv_tab5_stats_t){0};
    }
}

static void tft_flush(lv_display_t *disp, const lv_area_t *area, uint8_t *px_map);
static void tft_flush_wait(lv_display_t *disp);
static void touchpad_read(lv_indev_t *indev, lv_indev_data_t *data);

/* Real clock for LVGL. Without it, display.update(dt) would add a fixed dt, so
 * any delay in the loop would make animations run slower instead of skipping
 * frames. */
static uint32_t tick_ms(void) {
    return (uint32_t)(esp_timer_get_time() / 1000);
}

static void fail_closed(const char *what, esp_err_t result) {
    if (!flush_error_reported) {
        ESP_LOGE(TAG, "%s failed: %s; restarting safely", what, esp_err_to_name(result));
        flush_error_reported = true;
    }
    /* A failed handoff does not prove either scanout buffer is writable.
     * Restart instead of rotating buffers or hanging in LVGL's wait loop.
     * This only resets the CPU; persistent storage is not erased. */
    esp_restart();
}

void tft_init(void) {
    if (tab5board_display_init() != ESP_OK) {
        ESP_LOGE(TAG, "panel init failed; LVGL will have nothing to draw on");
        return;
    }

    uint16_t *framebuffer0 = NULL;
    uint16_t *framebuffer1 = NULL;
    if (tab5board_framebuffers(&framebuffer0, &framebuffer1) != ESP_OK) {
        ESP_LOGE(TAG, "panel framebuffers unavailable; LVGL will have nothing to draw on");
        return;
    }
    lvgl_framebuffers[0] = framebuffer0;
    lvgl_framebuffers[1] = framebuffer1;
    size_t nbytes = (size_t)TAB5BOARD_LCD_WIDTH * TAB5BOARD_LCD_HEIGHT * sizeof(uint16_t);

    /* tab5board_display_init() leaves the backlight off; light it once the
     * framebuffers are in hand (the panel is already scanning by then). */
    tab5board_backlight(100);

    lv_tick_set_cb(tick_ms);

    /* The Tab5 panel is 720x1280 portrait (TAB5BOARD_LCD_WIDTH/HEIGHT). */
    lv_display_t *disp = lv_display_create(TAB5BOARD_LCD_WIDTH, TAB5BOARD_LCD_HEIGHT);
    lv_display_set_flush_cb(disp, tft_flush);
    lv_display_set_flush_wait_cb(disp, tft_flush_wait);
    /* Start by drawing into fb1; fb0 is the initial scanout buffer. */
    lv_display_set_buffers(disp, framebuffer1, framebuffer0, nbytes,
        LV_DISPLAY_RENDER_MODE_DIRECT);

    ESP_LOGI(TAG, "LVGL on %ux%u RGB565, double-buffered direct render",
        TAB5BOARD_LCD_WIDTH, TAB5BOARD_LCD_HEIGHT);
}

static void tft_flush(lv_display_t *disp, const lv_area_t *area, uint8_t *px_map) {
    (void)area;
    stats.areas++;
    if (px_map != (uint8_t *)lvgl_framebuffers[0]
        && px_map != (uint8_t *)lvgl_framebuffers[1]) {
        if (!invalid_area_reported) {
            ESP_LOGE(TAG, "DIRECT render flushed an unknown buffer");
            invalid_area_reported = true;
        }
        /* Unknown buffer ownership must never be handed back to LVGL. */
        esp_restart();
        return;
    }

    /* In DIRECT mode LVGL calls flush once per changed area, all in the same
     * buffer. Only the last one closes the frame; the earlier ones have
     * nothing to do. */
    if (!lv_display_flush_is_last(disp)) {
        lv_display_flush_ready(disp);
        return;
    }

    /* draw_bitmap with the framebuffer itself does the cache write-back and
     * marks the buffer for the next scanout. The whole screen enters the
     * write-back because LVGL's sync copies also dirtied the cache. */
    int64_t started = esp_timer_get_time();
    esp_err_t result = tab5board_present_begin((const uint16_t *)px_map);
    stats.present_us += (uint64_t)(esp_timer_get_time() - started);
    stats.frames++;
    if (result != ESP_OK) {
        fail_closed("framebuffer presentation", result);
        return;
    }
    /* No flush_ready here: LVGL calls tft_flush_wait() before writing to the
     * buffer that was on screen again. */
}

static void tft_flush_wait(lv_display_t *disp) {
    (void)disp;
    int64_t started = esp_timer_get_time();
    esp_err_t result = tab5board_present_finish();
    stats.wait_us += (uint64_t)(esp_timer_get_time() - started);
    if (result != ESP_OK) {
        fail_closed("framebuffer handoff", result);
    }
}

void touchpad_init(void) {
    if (tab5board_touch_init() != ESP_OK) {
        ESP_LOGE(TAG, "touch init failed; the UI will be display-only");
        return;
    }
    lv_indev_t *indev = lv_indev_create();
    lv_indev_set_type(indev, LV_INDEV_TYPE_POINTER);
    lv_indev_set_read_cb(indev, touchpad_read);
    ESP_LOGI(TAG, "ST TDDI registered at 0x%02x", tab5board_touch_address());
}

/* Thin pass-through over the tab5board touch API. The ST TDDI's register
 * retry, repeat-last-good-sample and stale-press force-release all live in
 * tab5board (touch.c), so this callback only maps the primary point to
 * LVGL's indev state. No GT911-style debounce or stale timers here: adding
 * them would duplicate logic tab5board already owns and could fight its
 * force-release. */
static void touchpad_read(lv_indev_t *indev, lv_indev_data_t *data) {
    (void)indev;
    tab5board_touch_point_t point;
    esp_err_t result = tab5board_touch_read(&point);
    if (result != ESP_OK) {
        /* Only reachable when the controller never came up (the indev is not
         * registered in that case); report a release so LVGL can never see a
         * stuck press. */
        point.x = 0;
        point.y = 0;
        point.pressed = false;
    }
    data->state = point.pressed ? LV_INDEV_STATE_PRESSED : LV_INDEV_STATE_RELEASED;
    data->point.x = (int32_t)point.x;
    data->point.y = (int32_t)point.y;
}
