/*
 * Random bytes with the main entropy source of the chip switched on.
 *
 * esp_random() reads the hardware generator, but the noise that feeds it comes
 * from the SAR ADC, and the ESP-IDF bootloader switches that off before it
 * starts the app. On chips v3.x it stops the sampling of the generator too.
 * Without them Espressif calls the output "pseudo-random only":
 * https://github.com/espressif/esp-idf/issues/19637
 *
 * It can't simply stay on: the battery is read with the same ADC, and one
 * reading takes the ADC away from the generator. So it is switched on for each
 * request, and the request fails if no noise arrives.
 */
#include "p4board.h"

#include "bootloader_random.h"
#include "esp_random.h"
#include "esp_rom_sys.h"
#include "soc/adc_reg.h"
#include "soc/soc.h"

/* The ADC takes a sample every few microseconds. The last bits of a sample are
 * noise, so a running ADC shows many different values in a row. */
#define ALIVE_CHANGES    16
#define ALIVE_TIMEOUT_US 20000

static bool adc_is_sampling(void) {
    uint32_t last = REG_READ(ADC_SAR1_DATA_STATUS_REG);
    int changes = 0;
    for (int us = 0; us < ALIVE_TIMEOUT_US; us += 5) {
        esp_rom_delay_us(5);
        uint32_t now = REG_READ(ADC_SAR1_DATA_STATUS_REG);
        if (now != last && ++changes == ALIVE_CHANGES) {
            return true;
        }
        last = now;
    }
    return false;
}

esp_err_t p4board_random(void *buf, size_t len) {
    bootloader_random_enable();
    /* before and after: the source has to work during the whole request */
    bool ok = adc_is_sampling();
    if (ok) {
        esp_fill_random(buf, len);
        ok = adc_is_sampling();
    }
    bootloader_random_disable();
    return ok ? ESP_OK : ESP_ERR_INVALID_STATE;
}
