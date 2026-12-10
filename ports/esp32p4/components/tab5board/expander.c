/**
 * @file expander.c
 * @brief PI4IOE IO-expander handling for the Tab5: panel reset sequencing and
 * the radio power cut.
 *
 * The standalone port resolved two distinct PI4IOE chips on the shared I2C0
 * bus (see board_config.h):
 *
 *   - 0x43, a PI4IOE5V64xx, owns the panel reset lines. After power-up the
 *     expander defaults to Hi-Z + pull-down, holding LCD_RST low and keeping
 *     the ST7121 in reset. The M5Tab5-UserDemo (m5stack_tab5.c:258-286) and
 *     M5GFX (M5GFX.cpp:3135-3166) drive LCD_RST (bit4/G4) low for ~10 ms
 *     push-pull and release it via input + pull-up; M5Stack documents this as
 *     required for the Tab5. It must run before the DSI bus is created.
 *   - 0x44, a PI4IOE5V6408-2, owns power/charging/radio. WLAN_PWR_EN is
 *     output P0: the output latch at register 0x05 bit 0, active-high, feeding
 *     the ESP32-C6's 3.3 V rail (regulator U38). Clearing it powers the radio
 *     off -- the C-side equivalent of the standalone port's src/wlan.py
 *     disable(). The full power configuration (charger enable, USB rail,
 *     charge-status input) is done Python-side from platform_tab5.py's
 *     pi4ioe2_init() via the register-pointer I2C API, so it is not repeated
 *     here.
 *
 * The 0x43 sequencing below is ported verbatim from the standalone port's
 * tab5_dsi.c pi4io_lcd_rst_init().
 */

#include "board_config.h"
#include "driver/i2c_master.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "tab5board.h"

static const char *TAG = "tab5board-expander";

static i2c_master_dev_handle_t pi4io_dev;
static bool expander_ready;

static esp_err_t pi4io_write(i2c_master_dev_handle_t dev, uint8_t reg,
    uint8_t val) {
    uint8_t w[2] = { reg, val };
    return i2c_master_transmit(dev, w, 2, TAB5BOARD_PI4IO_TIMEOUT_MS);
}

esp_err_t tab5board_expander_init(void) {
    if (expander_ready) {
        return ESP_OK;
    }
    esp_err_t ret = tab5board_i2c_init();
    if (ret != ESP_OK) {
        return ret;
    }

    if (!pi4io_dev) {
        i2c_master_bus_handle_t bus = tab5board_i2c_bus();
        const i2c_device_config_t dev_cfg = {
            .dev_addr_length = I2C_ADDR_BIT_LEN_7,
            .device_address = TAB5BOARD_PI4IO_ADDR,
            .scl_speed_hz = TAB5BOARD_I2C_FREQUENCY_HZ,
        };
        ret = i2c_master_bus_add_device(bus, &dev_cfg, &pi4io_dev);
        if (ret != ESP_OK) {
            ESP_LOGE(TAG, "PI4IO 0x%02X not found: %s", TAB5BOARD_PI4IO_ADDR,
                esp_err_to_name(ret));
            return ret;
        }
    }

    /* Chip reset, then read it back (vendor: m5stack_tab5.c:258-262). */
    ret = pi4io_write(pi4io_dev, TAB5BOARD_PI4IO_REG_CHIP_RESET, 0xFF);
    if (ret != ESP_OK) {
        return ret;
    }
    uint8_t reg = TAB5BOARD_PI4IO_REG_CHIP_RESET;
    uint8_t rb[1];
    ret = i2c_master_transmit_receive(pi4io_dev, &reg, 1, rb, 1,
        TAB5BOARD_PI4IO_TIMEOUT_MS);
    if (ret != ESP_OK) {
        return ret;
    }

    /* Pull-ups on all pins (vendor: m5stack_tab5.c:265-271). */
    ret = pi4io_write(pi4io_dev, TAB5BOARD_PI4IO_REG_PULL_SEL, 0b01111111);
    if (ret != ESP_OK) {
        return ret;
    }
    ret = pi4io_write(pi4io_dev, TAB5BOARD_PI4IO_REG_PULL_EN, 0b01111111);
    if (ret != ESP_OK) {
        return ret;
    }

    /* Phase 1: drive LCD_RST (bit4) LOW, push-pull (vendor: 273-282).
     * bit4 LCD_RST=LOW, bit5 TDDI_RST=HIGH, bit6 CAM_RST=HIGH. The Tab5
     * camera reset is expander E1.P6, not a GPIO (tab5-spec.txt:460-472);
     * SOURCE's tab5_dsi.c:167 makes this same 0b01100110 write and its camera
     * streams with CAM_RST released here. Phase 2 only flips bit4 to input,
     * so bit6 stays driven HIGH for the whole boot -- the camera phase relies
     * on it (p4camera passes reset_pin=-1). */
    ret = pi4io_write(pi4io_dev, TAB5BOARD_PI4IO_REG_OUT_SET, 0b01100110);
    if (ret != ESP_OK) {
        return ret;
    }
    ret = pi4io_write(pi4io_dev, TAB5BOARD_PI4IO_REG_OUT_H_IM, 0b00000000);
    if (ret != ESP_OK) {
        return ret;
    }
    ret = pi4io_write(pi4io_dev, TAB5BOARD_PI4IO_REG_IO_DIR, 0b01111111);
    if (ret != ESP_OK) {
        return ret;
    }
    vTaskDelay(pdMS_TO_TICKS(10));

    /* Phase 2: release LCD_RST via input + pull-up (vendor: 283-286).
     * bit4 -> input, the pull-up releases RST. */
    ret = pi4io_write(pi4io_dev, TAB5BOARD_PI4IO_REG_IO_DIR, 0b01101111);
    if (ret != ESP_OK) {
        return ret;
    }
    vTaskDelay(pdMS_TO_TICKS(50));

    expander_ready = true;
    ESP_LOGI(TAG, "PI4IO 0x%02X ready, LCD_RST released", TAB5BOARD_PI4IO_ADDR);
    return ESP_OK;
}

esp_err_t tab5board_radio_off(void) {
    /* Read-modify-write the PIOE2 (0x44) output latch, like src/wlan.py:
     * clear P0 (WLAN_PWR_EN) to cut the C6 module's 3.3 V rail. */
    uint8_t out = 0;
    esp_err_t ret = tab5board_i2c_read(TAB5BOARD_PIOE2_ADDR,
        TAB5BOARD_PI4IO_REG_OUT_SET, &out, 1);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "radio off: read reg 0x05 failed: %s",
            esp_err_to_name(ret));
        return ret;
    }
    uint8_t masked = (uint8_t)(out & ~(1u << TAB5BOARD_RADIO_WLAN_PWR_BIT));
    ret = tab5board_i2c_write(TAB5BOARD_PIOE2_ADDR,
        TAB5BOARD_PI4IO_REG_OUT_SET, &masked, 1);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "radio off: write reg 0x05 failed: %s",
            esp_err_to_name(ret));
        return ret;
    }
    uint8_t confirm = 0;
    tab5board_i2c_read(TAB5BOARD_PIOE2_ADDR, TAB5BOARD_PI4IO_REG_OUT_SET,
        &confirm, 1);
    ESP_LOGI(TAG, "C6 module power disabled (E2.P0=%d)", confirm & 0x01);
    return ESP_OK;
}