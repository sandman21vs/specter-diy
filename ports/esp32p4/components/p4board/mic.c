/*
 * Raw samples of the two on-board microphones, for their noise.
 *
 * The microphones hang on an ES7210 converter: I2C for its registers, I2S for
 * the samples. It runs only inside p4board_mic() and is powered down again.
 *
 * Pins and I2C address: Waveshare BSP esp32_p4_wifi6_touch_lcd_4_3. Registers:
 * the es7210 driver of Espressif (esp-bsp, Apache-2.0), for 16 kHz, 16 bits and
 * a 4.096 MHz MCLK.
 */
#include "p4board.h"

#include "driver/i2s_std.h"

#define MIC_ADDRESS     0x40
#define MIC_RATE        16000
#define MIC_TIMEOUT_MS  500
/* The converter needs a moment after power on. Its first samples are zeros. */
#define MIC_SETTLE_BYTES (MIC_RATE / 5 * 4)

static const uint8_t MIC_ON[][2] = {
    {0x00, 0xFF}, {0x00, 0x32}, /* reset */
    {0x01, 0x00},               /* all clocks on */
    {0x09, 0x30}, {0x0A, 0x30}, /* start-up times */
    {0x23, 0x2A}, {0x22, 0x0A}, {0x21, 0x2A}, {0x20, 0x0A}, /* high-pass */
    {0x11, 0x60}, {0x12, 0x00}, /* I2S, 16 bits */
    {0x40, 0xC3},               /* analog power */
    {0x41, 0x70}, {0x42, 0x70}, /* microphone bias 2.87 V */
    {0x43, 0x1E}, {0x44, 0x1E}, {0x45, 0x1E}, {0x46, 0x1E}, /* gain 37.5 dB */
    {0x47, 0x08}, {0x48, 0x08}, {0x49, 0x08}, {0x4A, 0x08}, /* inputs on */
    {0x07, 0x20}, {0x02, 0xC1}, {0x04, 0x01}, {0x05, 0x00}, /* clock ratios */
    {0x06, 0x04}, {0x4B, 0x0F}, {0x4C, 0x0F}, /* power on */
    {0x00, 0x71}, {0x00, 0x41}, /* start */
};

static const uint8_t MIC_OFF[][2] = {
    {0x47, 0xFF}, {0x48, 0xFF}, {0x49, 0xFF}, {0x4A, 0xFF},
    {0x4B, 0xFF}, {0x4C, 0xFF}, {0x40, 0xC0}, {0x01, 0x7F}, {0x06, 0x07},
};

static esp_err_t write_registers(const uint8_t (*registers)[2], size_t count) {
    esp_err_t result = ESP_OK;
    for (size_t i = 0; i < count; i++) {
        esp_err_t one = p4board_i2c_write(MIC_ADDRESS, registers[i], 2);
        if (result == ESP_OK) {
            result = one;
        }
    }
    return result;
}

static esp_err_t read_samples(i2s_chan_handle_t channel, uint8_t *data, size_t size) {
    size_t done = 0;
    for (size_t skipped = 0; skipped < MIC_SETTLE_BYTES; skipped += done) {
        size_t part = size < MIC_SETTLE_BYTES - skipped ? size : MIC_SETTLE_BYTES - skipped;
        esp_err_t result = i2s_channel_read(channel, data, part, &done, MIC_TIMEOUT_MS);
        if (result != ESP_OK) {
            return result;
        }
    }
    esp_err_t result = i2s_channel_read(channel, data, size, &done, MIC_TIMEOUT_MS);
    return result != ESP_OK ? result : done == size ? ESP_OK : ESP_ERR_INVALID_SIZE;
}

esp_err_t p4board_mic(uint8_t *data, size_t size) {
    i2s_chan_handle_t channel = NULL;
    i2s_chan_config_t channel_config = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_AUTO, I2S_ROLE_MASTER);
    const i2s_std_config_t config = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(MIC_RATE),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO),
        .gpio_cfg = {
            .mclk = GPIO_NUM_13,
            .bclk = GPIO_NUM_12,
            .ws = GPIO_NUM_10,
            .dout = I2S_GPIO_UNUSED,
            .din = GPIO_NUM_11,
        },
    };

    esp_err_t result = p4board_i2c_probe(MIC_ADDRESS);
    if (result != ESP_OK) {
        return result;
    }
    result = i2s_new_channel(&channel_config, NULL, &channel);
    if (result != ESP_OK) {
        return result;
    }
    result = i2s_channel_init_std_mode(channel, &config);
    if (result == ESP_OK) {
        result = i2s_channel_enable(channel);
    }
    if (result == ESP_OK) {
        result = write_registers(MIC_ON, sizeof(MIC_ON) / sizeof(MIC_ON[0]));
        if (result == ESP_OK) {
            result = read_samples(channel, data, size);
        }
        esp_err_t off = write_registers(MIC_OFF, sizeof(MIC_OFF) / sizeof(MIC_OFF[0]));
        if (result == ESP_OK) {
            result = off;
        }
        i2s_channel_disable(channel);
    }
    i2s_del_channel(channel);
    return result;
}
