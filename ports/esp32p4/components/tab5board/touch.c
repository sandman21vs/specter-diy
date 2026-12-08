/**
 * @file touch.c
 * @brief ST TDDI capacitive touch over the shared I2C0 bus, LVGL-free C API.
 *
 * The touch controller is integrated in the ST7121/ST7123 display IC (TDDI),
 * not a standalone GT911. It is reached over the shared I2C0 bus at address
 * 0x55 with 16-bit big-endian registers. INT=GPIO 23 is unused (polled read);
 * the TDDI reset is held by the 0x43 expander (TDDI_RST, bit5).
 *
 * The register retry, the rate-limited warning and the consecutive-dead-sample
 * force-release are ported faithfully from the standalone port's
 * tab5_touch.c; the LVGL v6 indev callback is dropped in favour of a plain
 * point-state read that the Phase 2C indev wrapper consumes.
 */

#include <stdbool.h>
#include <stdint.h>

#include "board_config.h"
#include "driver/i2c_master.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "tab5board.h"

static const char *TAG = "tab5board-touch";
static i2c_master_dev_handle_t st_tddi_dev;

/* Read `len` bytes from 16-bit register `reg` into `buf`.
 *
 * The ST TDDI shares the display controller and is sometimes busy driving the
 * panel, stretching SCL past a short timeout; ESP-IDF then logs
 * "I2C software timeout" and the transaction fails. 30 ms per attempt (a
 * 70-byte read at 400 kHz takes ~1.6 ms) tolerates those busy periods; retry a
 * few times with a short delay before giving up. */
static esp_err_t st_tddi_read_reg(uint16_t reg, uint8_t *buf, size_t len) {
    uint8_t addr[2] = { (uint8_t)(reg >> 8), (uint8_t)(reg & 0xFF) };
    esp_err_t err;
    for (int attempt = 0; attempt < TAB5BOARD_TOUCH_MAX_ATTEMPTS; attempt++) {
        err = i2c_master_transmit_receive(st_tddi_dev, addr, 2, buf, len,
            TAB5BOARD_TOUCH_TIMEOUT_MS);
        if (err == ESP_OK) {
            return ESP_OK;
        }
        vTaskDelay(pdMS_TO_TICKS(2));
    }
    /* The touch poll runs every 30 ms, so a stuck bus must not spam the log:
     * warn at most once per second with a running consecutive-failure count. */
    static int fail_count;
    static int64_t last_log_us;
    fail_count++;
    int64_t now = esp_timer_get_time();
    if (now - last_log_us >= 1000000) {
        last_log_us = now;
        ESP_LOGW(TAG, "read reg 0x%04x failed after %d attempts: %s (%d consecutive failures)",
            reg, TAB5BOARD_TOUCH_MAX_ATTEMPTS, esp_err_to_name(err), fail_count);
    }
    return err;
}

static bool st_tddi_read_point(int *x, int *y, bool *pressed) {
    uint8_t adv;
    uint8_t buf[TAB5BOARD_TOUCH_REPORT_BYTES];

    *x = 0;
    *y = 0;
    *pressed = false;

    /* Step 1: does this report carry coordinates? */
    if (st_tddi_read_reg(TAB5BOARD_TOUCH_ADV_INFO_REG, &adv, 1) != ESP_OK) {
        return false;
    }
    if ((adv & TAB5BOARD_TOUCH_WITH_COORD_BIT) == 0) {
        return true;
    }

    /* Step 2: read the full 10-point coordinate range in one transaction.
     * Reading through the last supported point clears the with_coord bit so
     * the controller advances to the next report. */
    if (st_tddi_read_reg(TAB5BOARD_TOUCH_REPORT_COORD_REG, buf,
        TAB5BOARD_TOUCH_REPORT_BYTES) != ESP_OK) {
        return false;
    }

    /* Step 3: return the first valid point (primary touch). */
    for (int i = 0; i < TAB5BOARD_TOUCH_MAX_POINTS; i++) {
        const uint8_t *pt = &buf[i * TAB5BOARD_TOUCH_POINT_BYTES];
        if (pt[0] & TAB5BOARD_TOUCH_POINT_VALID_BIT) {
            /* x = (X_H & 0x3F) << 8 | X_L, y = Y_H << 8 | Y_L. */
            *x = ((pt[0] & 0x3F) << 8) | pt[1];
            *y = (pt[2] << 8) | pt[3];
            *pressed = true;
            break;
        }
    }
    return true;
}

esp_err_t tab5board_touch_init(void) {
    if (st_tddi_dev) {
        return ESP_OK;
    }
    esp_err_t ret = tab5board_i2c_init();
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "I2C bus init failed: %s", esp_err_to_name(ret));
        return ret;
    }
    i2c_master_bus_handle_t bus = tab5board_i2c_bus();
    if (bus == NULL) {
        ESP_LOGE(TAG, "I2C bus not ready");
        return ESP_ERR_INVALID_STATE;
    }

    i2c_device_config_t dev_cfg = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address = TAB5BOARD_TOUCH_I2C_ADDRESS,
        .scl_speed_hz = TAB5BOARD_I2C_FREQUENCY_HZ,
    };
    ret = i2c_master_bus_add_device(bus, &dev_cfg, &st_tddi_dev);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "ST TDDI device add failed: %s", esp_err_to_name(ret));
        return ret;
    }

    /* Confirm the touch firmware and log which IC we see. */
    uint8_t fw = 0;
    if (st_tddi_read_reg(TAB5BOARD_TOUCH_FW_VERSION_REG, &fw, 1) != ESP_OK) {
        ESP_LOGW(TAG, "could not read FW version reg 0x0000");
    } else {
        switch (fw) {
        case 1:
            ESP_LOGI(TAG, "ST TDDI touch: ST7121 firmware detected");
            break;
        case 3:
            ESP_LOGI(TAG, "ST TDDI touch: ST7123 firmware detected");
            break;
        default:
            ESP_LOGW(TAG, "ST TDDI touch: unknown FW version %d", fw);
            break;
        }
    }

    ESP_LOGI(TAG, "ST TDDI touch initialized (I2C addr 0x%02X)",
        TAB5BOARD_TOUCH_I2C_ADDRESS);
    return ESP_OK;
}

uint8_t tab5board_touch_address(void) {
    return TAB5BOARD_TOUCH_I2C_ADDRESS;
}

esp_err_t tab5board_touch_read(tab5board_touch_point_t *point) {
    if (!point) {
        return ESP_ERR_INVALID_ARG;
    }
    if (!st_tddi_dev) {
        return ESP_ERR_INVALID_STATE;
    }

    static bool last_pressed = false;
    static int last_x = 0;
    static int last_y = 0;
    static int failed_samples = 0;
    int x;
    int y;
    bool pressed;

    if (!st_tddi_read_point(&x, &y, &pressed)) {
        failed_samples++;
        if (failed_samples >= TAB5BOARD_TOUCH_MAX_FAILED_SAMPLES) {
            /* The bus has been dead long enough that a stale press must not
             * stick: force a release once (log only on the transition), then
             * keep reporting release while it stays dead. */
            if (last_pressed) {
                ESP_LOGW(TAG, "no touch data for %d samples; forcing release",
                    failed_samples);
                last_pressed = false;
            }
            point->pressed = false;
        } else {
            /* Transient glitch (the TDDI stretches the clock while busy):
             * repeat the last good sample so an in-progress press is not lost. */
            point->pressed = last_pressed;
        }
        point->x = (uint16_t)last_x;
        point->y = (uint16_t)last_y;
        return ESP_OK;
    }

    failed_samples = 0;
    if (pressed) {
        /* Track the last pressed point so a release (no-coordinate reports
         * zero x/y) still reports where the finger was. */
        last_x = x;
        last_y = y;
    }
    point->x = (uint16_t)(pressed ? x : last_x);
    point->y = (uint16_t)(pressed ? y : last_y);
    point->pressed = pressed;
    if (pressed != last_pressed) {
        ESP_LOGI(TAG, "touch %s at (%d,%d)", pressed ? "press" : "release",
            x, y);
        last_pressed = pressed;
    }
    return ESP_OK;
}