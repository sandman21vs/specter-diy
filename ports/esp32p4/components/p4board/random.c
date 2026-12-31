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
#include "hal/adc_ll.h"
#include "hal/adc_types.h"
#include "soc/adc_reg.h"
#include "soc/soc.h"

/* bootloader_random_enable() sets a fixed ADC offset (2166) that leaves the
 * sampled signal only some 14 steps above zero. A chip that is a little off, or
 * a drift, pushes it below zero: every sample is then 0 and there is no noise.
 * A smaller offset lifts the signal well above zero and the noise stays the
 * same. The other values are for a chip where the first one does not work. */
static const uint32_t ADC_OFFSETS[] = {1500, 1000, 2000};

/* A running ADC gives a sample every few microseconds and the last bits are
 * noise. Zeros are skipped: about every second sample is 0 even when all is
 * well, so a switch between 0 and one fixed value is not noise. */
#define ADC_SAMPLE_MASK  0xFFF
#define ALIVE_CHANGES    16
#define ALIVE_TIMEOUT_US 20000

static bool adc_is_noisy(void) {
    uint32_t last = 0;
    int changes = 0;
    for (int us = 0; us < ALIVE_TIMEOUT_US; us += 5) {
        esp_rom_delay_us(5);
        uint32_t now = REG_READ(ADC_SAR1_DATA_STATUS_REG) & ADC_SAMPLE_MASK;
        if (now == 0) {
            continue;
        }
        if (last != 0 && now != last && ++changes == ALIVE_CHANGES) {
            return true;
        }
        last = now;
    }
    return false;
}

esp_err_t p4board_random(void *buf, size_t len) {
    bool ok = false;
    for (size_t i = 0; !ok && i < sizeof(ADC_OFFSETS) / sizeof(ADC_OFFSETS[0]); i++) {
        bootloader_random_enable();
        adc_ll_set_calibration_param(ADC_UNIT_1, ADC_OFFSETS[i]);
        /* before and after: the source has to work during the whole request */
        ok = adc_is_noisy();
        if (ok) {
            esp_fill_random(buf, len);
            ok = adc_is_noisy();
        }
        bootloader_random_disable();
    }
    return ok ? ESP_OK : ESP_ERR_INVALID_STATE;
}
