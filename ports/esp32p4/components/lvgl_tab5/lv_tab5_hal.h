/**
 * @file lv_tab5_hal.h
 * @brief LVGL display and input hooks for the M5Stack Tab5.
 */

#ifndef LV_TAB5_HAL_H
#define LV_TAB5_HAL_H

#include <stdbool.h>
#include <stdint.h>

void tft_init(void);
void touchpad_init(void);

/* Performance counters, accumulated since the last reset. */
typedef struct {
    uint32_t frames;        /* frames presented to the panel */
    uint32_t areas;         /* redrawn areas (flushes) */
    uint64_t wait_us;       /* time waiting for the panel to free the buffer */
    uint64_t present_us;    /* cache write-back + swap request */
} lv_tab5_stats_t;

void lv_tab5_stats(lv_tab5_stats_t *out, bool reset);

#endif  // LV_TAB5_HAL_H
