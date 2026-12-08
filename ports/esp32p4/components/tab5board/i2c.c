/**
 * @file i2c.c
 * @brief Shared I2C0 master bus and register-pointer access for the Tab5.
 *
 * One bus on GPIO 31/32 carries the ST TDDI touch (0x55), both PI4IOE
 * expanders (0x43/0x44) and the INA226 fuel gauge (0x41). The new I2C master
 * driver owns the pins, so machine.I2C(0) cannot coexist: every device on
 * these pins goes through here. The bus is created lazily and idempotently;
 * the touch and expander modules add their own persistent device handles,
 * while the register-pointer API below keeps a single transient handle and
 * re-selects it per address (the standalone port cached four, which is more
 * state than a diagnostic read needs).
 *
 * Bus config and pins are ported from the standalone port's tab5_i2c.c; the
 * register-pointer read/write semantics are ported from display_tab5.c's
 * display_i2c_read/display_i2c_write.
 */

#include <stddef.h>
#include <string.h>

#include "board_config.h"
#include "driver/i2c_master.h"
#include "esp_log.h"
#include "tab5board.h"

static const char *TAG = "tab5board-i2c";

static i2c_master_bus_handle_t bus;
static i2c_master_dev_handle_t device;
static uint8_t device_address;

esp_err_t tab5board_i2c_init(void) {
    if (bus) {
        return ESP_OK;
    }
    const i2c_master_bus_config_t bus_config = {
        .i2c_port = TAB5BOARD_I2C_PORT,
        .sda_io_num = TAB5BOARD_I2C_SDA_GPIO,
        .scl_io_num = TAB5BOARD_I2C_SCL_GPIO,
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .flags.enable_internal_pullup = true,
    };
    esp_err_t result = i2c_new_master_bus(&bus_config, &bus);
    if (result != ESP_OK) {
        ESP_LOGE(TAG, "I2C0 bus init failed: %s", esp_err_to_name(result));
        return result;
    }
    ESP_LOGI(TAG, "I2C0 bus ready (SDA=GPIO%d SCL=GPIO%d)",
        TAB5BOARD_I2C_SDA_GPIO, TAB5BOARD_I2C_SCL_GPIO);
    return ESP_OK;
}

void *tab5board_i2c_bus(void) {
    /* Devolvido como void* para nao obrigar quem chama a incluir o header do
     * driver I2C so para repassar o handle adiante. */
    return bus;
}

static esp_err_t select_device(uint8_t address) {
    if (!bus && tab5board_i2c_init() != ESP_OK) {
        return ESP_ERR_INVALID_STATE;
    }
    if (device && device_address == address) {
        return ESP_OK;
    }
    if (device) {
        i2c_master_bus_rm_device(device);
    }
    device = NULL;

    const i2c_device_config_t config = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address = address,
        .scl_speed_hz = TAB5BOARD_I2C_FREQUENCY_HZ,
    };
    esp_err_t result = i2c_master_bus_add_device(bus, &config, &device);
    if (result != ESP_OK) {
        device = NULL;
        return result;
    }
    device_address = address;
    return ESP_OK;
}

void tab5board_i2c_release(void) {
    if (device) {
        i2c_master_bus_rm_device(device);
    }
    device = NULL;
    device_address = 0;
}

esp_err_t tab5board_i2c_read(uint8_t address, uint8_t reg, uint8_t *data,
    size_t size) {
    if (size && !data) {
        return ESP_ERR_INVALID_ARG;
    }
    esp_err_t result = select_device(address);
    if (result != ESP_OK) {
        return result;
    }
    /* 8-bit register pointer, then a repeated-start read. */
    return i2c_master_transmit_receive(device, &reg, 1, data, size,
        TAB5BOARD_I2C_TIMEOUT_MS);
}

esp_err_t tab5board_i2c_write(uint8_t address, uint8_t reg,
    const uint8_t *data, size_t size) {
    if (size > 32) {
        return ESP_ERR_INVALID_ARG;
    }
    if (size && !data) {
        return ESP_ERR_INVALID_ARG;
    }
    esp_err_t result = select_device(address);
    if (result != ESP_OK) {
        return result;
    }
    /* 8-bit register pointer followed by the payload, one transaction. */
    uint8_t tx[33];
    tx[0] = reg;
    if (size) {
        memcpy(tx + 1, data, size);
    }
    return i2c_master_transmit(device, tx, size + 1, TAB5BOARD_I2C_TIMEOUT_MS);
}