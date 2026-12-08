/**
 * @file display.c
 * @brief ST7121 MIPI-DSI panel and backlight for the M5Stack Tab5.
 *
 * Ported from the standalone Tab5 port (tab5/usermods/udisplay_tab5/
 * tab5_dsi.c): the ST7121 vendor init sequence (esp_lcd_st7121.c, copied from
 * M5Tab5-UserDemo), the MIPI DSI PHY LDO, the LEDC backlight and the PI4IOE
 * LCD_RST sequencing live here or in expander.c. All LVGL parts of the
 * standalone port (draw buffer, flush callback, lv_disp registration) are
 * dropped: this component is LVGL-free and exposes the panel's two scanout
 * framebuffers plus a synchronized present API, mirroring the p4board
 * component model so the Phase 2C LVGL HAL can consume it directly.
 *
 * Display model: the target's two-framebuffer scanout (num_fbs=2, RGB565,
 * use_dma2d=false), NOT the standalone port's single CPU-copy draw buffer.
 * The standalone model stays the documented fallback if the panel misbehaves
 * with two framebuffers.
 *
 * The IDF 5.5.5 DSI fix from p4board is carried over: phy_clk_src is left at 0
 * so the rev-aware clock source is selected (see the comment at the bus
 * config).
 */

#include <stddef.h>
#include <stdint.h>

#include "board_config.h"
#include "driver/ledc.h"
#include "esp_attr.h"
#include "esp_cache.h"
#include "esp_lcd_mipi_dsi.h"
#include "esp_lcd_panel_io.h"
#include "esp_lcd_panel_ops.h"
#include "esp_lcd_st7121.h"
#include "esp_ldo_regulator.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "tab5board.h"

#define DISPLAY_EVENT_TIMEOUT_MS 100U

static const char *TAG = "tab5board-display";
static esp_ldo_channel_handle_t dsi_ldo;
static esp_lcd_dsi_bus_handle_t dsi_bus;
static esp_lcd_panel_io_handle_t panel_io;
static esp_lcd_panel_handle_t dpi_panel;
static uint16_t *lcd_framebuffers[2];
static SemaphoreHandle_t frame_complete_semaphore;
static bool present_pending;
/* Quantos fins de quadro present_finish() precisa ver (1 ou 2, ver begin). */
static uint8_t present_events_needed;
/* Nucleo em que o ISR de fim de quadro roda; -1 ate o primeiro quadro. */
static volatile int display_isr_core = -1;
static portMUX_TYPE present_lock = portMUX_INITIALIZER_UNLOCKED;
static bool framebuffer_state_known;
static bool display_timeout_reported;
static bool backlight_timer_initialized;
static bool backlight_channel_initialized;

/* These callbacks run from the MIPI-DSI bridge / DMA ISR. They only wake the
 * task that is waiting for a safe frame boundary; LVGL is called from its
 * normal MicroPython update task, never from interrupt context. */
static bool IRAM_ATTR display_on_frame_complete(esp_lcd_panel_handle_t panel,
    esp_lcd_dpi_panel_event_data_t *event_data, void *user_ctx) {
    (void)panel;
    (void)event_data;
    (void)user_ctx;
    display_isr_core = xPortGetCoreID();
    BaseType_t task_woken = pdFALSE;
    if (frame_complete_semaphore) {
        xSemaphoreGiveFromISR(frame_complete_semaphore, &task_woken);
    }
    return task_woken == pdTRUE;
}

static esp_err_t wait_for_display_event(SemaphoreHandle_t semaphore,
    const char *event_name) {
    if (xSemaphoreTake(semaphore, pdMS_TO_TICKS(DISPLAY_EVENT_TIMEOUT_MS)) != pdTRUE) {
        if (!display_timeout_reported) {
            ESP_LOGW(TAG, "timed out waiting for display %s", event_name);
            display_timeout_reported = true;
        }
        return ESP_ERR_TIMEOUT;
    }
    return ESP_OK;
}

/* ============================== backlight ============================== */

esp_err_t tab5board_backlight(uint32_t percent) {
    if (percent > 100U) {
        return ESP_ERR_INVALID_ARG;
    }
    uint32_t duty = (TAB5BOARD_BACKLIGHT_DUTY_MAX * percent) / 100U;
    esp_err_t result = ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, duty);
    if (result == ESP_OK) {
        result = ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
    }
    return result;
}

static esp_err_t init_backlight(void) {
    const ledc_timer_config_t timer_config = {
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .duty_resolution = LEDC_TIMER_12_BIT,
        .timer_num = LEDC_TIMER_0,
        .freq_hz = TAB5BOARD_BACKLIGHT_FREQ_HZ,
        .clk_cfg = LEDC_AUTO_CLK,
    };
    esp_err_t result = ledc_timer_config(&timer_config);
    if (result != ESP_OK) {
        return result;
    }
    backlight_timer_initialized = true;
    const ledc_channel_config_t channel_config = {
        .gpio_num = TAB5BOARD_LCD_BACKLIGHT_GPIO,
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .channel = LEDC_CHANNEL_0,
        .intr_type = LEDC_INTR_DISABLE,
        .timer_sel = LEDC_TIMER_0,
        .duty = 0,
        .hpoint = 0,
        .flags.output_invert = TAB5BOARD_LCD_BACKLIGHT_INVERTED,
    };
    result = ledc_channel_config(&channel_config);
    backlight_channel_initialized = (result == ESP_OK);
    return result;
}

/* ================================ init ================================= */

esp_err_t tab5board_display_init(void) {
    if (dpi_panel) {
        return ESP_OK;
    }
    display_timeout_reported = false;

    esp_err_t result = init_backlight();
    if (result == ESP_OK) {
        result = tab5board_backlight(0);
    }
    if (result != ESP_OK) {
        goto fail;
    }

    /* Release the ST7121 reset (PI4IOE LCD_RST) and power the expander before
     * touching the DSI PHY; the expander's default pull-down otherwise holds
     * the panel in reset. Must run before the DSI bus is created. */
    result = tab5board_expander_init();
    if (result != ESP_OK) {
        ESP_LOGE(TAG, "PI4IOE LCD_RST init failed: %s", esp_err_to_name(result));
        goto fail;
    }

    /* Power the MIPI DSI PHY (LDO_VO3 -> VDD_MIPI_DPHY) so the PHY can leave
     * the "No Power" state; same as the M5Tab5-UserDemo BSP. */
    const esp_ldo_channel_config_t ldo_config = {
        .chan_id = TAB5BOARD_LCD_DSI_LDO_CHANNEL,
        .voltage_mv = TAB5BOARD_LCD_DSI_LDO_MV,
    };
    if ((result = esp_ldo_acquire_channel(&ldo_config, &dsi_ldo)) != ESP_OK) {
        ESP_LOGE(TAG, "acquire DSI PHY LDO failed: %s", esp_err_to_name(result));
        goto fail;
    }

    /* Create the MIPI DSI bus (initializes the DSI PHY as well). */
    esp_lcd_dsi_bus_config_t bus_config = {
        .bus_id = 0,
        .num_data_lanes = TAB5BOARD_LCD_DSI_LANES,
        /* phy_clk_src fica em 0 de proposito: o esp_lcd escolhe PLL_F20M em
         * silicio < v3.0 e XTAL em v3.x. MIPI_DSI_PHY_CLK_SRC_DEFAULT e o
         * PLL_F20M legado, que nao existe na arvore de clock do v3.x e faz o
         * esp_lcd_new_dsi_bus() abortar (odudex/Kern a9d3f7a). O port
         * standalone da Tab5 pinava MIPI_DSI_PHY_CLK_SRC_DEFAULT e abortava no
         * silicio P4 v3.x. */
        .lane_bit_rate_mbps = TAB5BOARD_LCD_DSI_LANE_BITRATE_MBPS,
    };
    if ((result = esp_lcd_new_dsi_bus(&bus_config, &dsi_bus)) != ESP_OK) {
        ESP_LOGE(TAG, "new DSI bus failed: %s", esp_err_to_name(result));
        goto fail;
    }
    /* PHY settling delay from the standalone port (tab5_dsi.c). */
    vTaskDelay(pdMS_TO_TICKS(1000));

    /* DBI interface to send the LCD init commands and parameters. */
    const esp_lcd_dbi_io_config_t io_config = {
        .virtual_channel = 0,
        .lcd_cmd_bits = 8,
        .lcd_param_bits = 8,
    };
    if ((result = esp_lcd_new_panel_io_dbi(dsi_bus, &io_config, &panel_io)) != ESP_OK) {
        ESP_LOGE(TAG, "new panel IO failed: %s", esp_err_to_name(result));
        goto fail;
    }

    /* Video-mode (DPI) panel config, passed to the ST7121 vendor driver.
     * Two RGB565 framebuffers in PSRAM, scanned out by the DPI DMA; no
     * framebuffer-copy engine on this path. */
    esp_lcd_dpi_panel_config_t dpi_config = {
        .virtual_channel = 0,
        .dpi_clk_src = MIPI_DSI_DPI_CLK_SRC_DEFAULT,
        .dpi_clock_freq_mhz = TAB5BOARD_LCD_DPI_CLOCK_MHZ,
        .pixel_format = LCD_COLOR_PIXEL_FORMAT_RGB565,
        .num_fbs = 2,
        .video_timing = {
            .h_size = TAB5BOARD_LCD_WIDTH,
            .v_size = TAB5BOARD_LCD_HEIGHT,
            .hsync_back_porch = TAB5BOARD_LCD_HSYNC_BACK_PORCH,
            .hsync_pulse_width = TAB5BOARD_LCD_HSYNC_PULSE_WIDTH,
            .hsync_front_porch = TAB5BOARD_LCD_HSYNC_FRONT_PORCH,
            .vsync_back_porch = TAB5BOARD_LCD_VSYNC_BACK_PORCH,
            .vsync_pulse_width = TAB5BOARD_LCD_VSYNC_PULSE_WIDTH,
            .vsync_front_porch = TAB5BOARD_LCD_VSYNC_FRONT_PORCH,
        },
        .flags.use_dma2d = false,
    };

    /* Keep frame completions as a count: two DMA completions may arrive
     * before the waiting task runs, and both are needed for a safe handoff. */
    frame_complete_semaphore = xSemaphoreCreateCounting(UINT32_MAX, 0);
    if (!frame_complete_semaphore) {
        result = ESP_ERR_NO_MEM;
        goto fail;
    }

    /* Vendor driver: creates the DPI panel and sends the ST7121 init sequence
     * (built-in vendor_specific_init_default) over DBI. */
    st7121_vendor_config_t vendor_config = {
        .init_cmds = NULL,
        .init_cmds_size = 0,
        .mipi_config = {
            .dsi_bus = dsi_bus,
            .dpi_config = &dpi_config,
        },
    };
    const esp_lcd_panel_dev_config_t lcd_dev_config = {
        .bits_per_pixel = 24,
        .rgb_ele_order = LCD_RGB_ELEMENT_ORDER_RGB,
        .reset_gpio_num = -1,
        .vendor_config = &vendor_config,
    };
    if ((result = esp_lcd_new_panel_st7121(panel_io, &lcd_dev_config, &dpi_panel)) != ESP_OK) {
        ESP_LOGE(TAG, "new st7121 panel failed: %s", esp_err_to_name(result));
        goto fail;
    }

    const esp_lcd_dpi_panel_event_callbacks_t display_callbacks = {
        .on_frame_buf_complete = display_on_frame_complete,
    };
    if ((result = esp_lcd_dpi_panel_register_event_callbacks(dpi_panel,
        &display_callbacks, NULL)) != ESP_OK) {
        goto fail;
    }

    void *framebuffer0 = NULL;
    void *framebuffer1 = NULL;
    if ((result = esp_lcd_panel_reset(dpi_panel)) != ESP_OK ||
        (result = esp_lcd_panel_init(dpi_panel)) != ESP_OK ||
        (result = esp_lcd_panel_disp_on_off(dpi_panel, true)) != ESP_OK ||
        (result = esp_lcd_dpi_panel_get_frame_buffer(dpi_panel, 2,
            &framebuffer0, &framebuffer1)) != ESP_OK) {
        ESP_LOGE(TAG, "panel bring-up failed: %s", esp_err_to_name(result));
        goto fail;
    }

    lcd_framebuffers[0] = (uint16_t *)framebuffer0;
    lcd_framebuffers[1] = (uint16_t *)framebuffer1;
    framebuffer_state_known = true;

    ESP_LOGI(TAG, "ST7121 %ux%u active: DSI=%u lanes at %u Mbps, LDO=%d/%d mV",
        TAB5BOARD_LCD_WIDTH, TAB5BOARD_LCD_HEIGHT, TAB5BOARD_LCD_DSI_LANES,
        TAB5BOARD_LCD_DSI_LANE_BITRATE_MBPS, TAB5BOARD_LCD_DSI_LDO_CHANNEL,
        TAB5BOARD_LCD_DSI_LDO_MV);
    return ESP_OK;

fail:
    ESP_LOGE(TAG, "display init failed: %s", esp_err_to_name(result));
    tab5board_display_deinit();
    return result;
}

void tab5board_display_deinit(void) {
    if (backlight_channel_initialized) {
        tab5board_backlight(0);
        ledc_stop(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, 0);
        gpio_reset_pin(TAB5BOARD_LCD_BACKLIGHT_GPIO);
        backlight_channel_initialized = false;
    }
    if (backlight_timer_initialized) {
        ledc_timer_pause(LEDC_LOW_SPEED_MODE, LEDC_TIMER_0);
        const ledc_timer_config_t timer_config = {
            .speed_mode = LEDC_LOW_SPEED_MODE,
            .timer_num = LEDC_TIMER_0,
            .deconfigure = true,
        };
        ledc_timer_config(&timer_config);
        backlight_timer_initialized = false;
    }
    if (dpi_panel) {
        esp_lcd_panel_del(dpi_panel);
        dpi_panel = NULL;
    }
    lcd_framebuffers[0] = NULL;
    lcd_framebuffers[1] = NULL;
    framebuffer_state_known = false;
    present_pending = false;
    if (panel_io) {
        esp_lcd_panel_io_del(panel_io);
        panel_io = NULL;
    }
    if (dsi_bus) {
        esp_lcd_del_dsi_bus(dsi_bus);
        dsi_bus = NULL;
    }
    if (dsi_ldo) {
        esp_ldo_release_channel(dsi_ldo);
        dsi_ldo = NULL;
    }
    if (frame_complete_semaphore) {
        vSemaphoreDelete(frame_complete_semaphore);
        frame_complete_semaphore = NULL;
    }
}

/* ============================== present ================================ */

esp_err_t tab5board_framebuffers(uint16_t **fb0, uint16_t **fb1) {
    if (!fb0 || !fb1) {
        return ESP_ERR_INVALID_ARG;
    }
    if (!dpi_panel || !lcd_framebuffers[0] || !lcd_framebuffers[1]) {
        return ESP_ERR_INVALID_STATE;
    }
    *fb0 = lcd_framebuffers[0];
    *fb1 = lcd_framebuffers[1];
    return ESP_OK;
}

esp_err_t tab5board_present_begin(const uint16_t *framebuffer) {
    if (!dpi_panel || !framebuffer || !frame_complete_semaphore) {
        return ESP_ERR_INVALID_STATE;
    }
    if (!framebuffer_state_known || present_pending) {
        return ESP_ERR_INVALID_STATE;
    }

    /* The requested buffer must be one of the two panel framebuffers. */
    if (framebuffer != lcd_framebuffers[0] && framebuffer != lcd_framebuffers[1]) {
        return ESP_ERR_INVALID_ARG;
    }

    /* Write the whole frame back from cache before the DMA can see it. Done
     * here, outside the critical section below, because it is the slow part. */
    size_t framebuffer_size = (size_t)TAB5BOARD_LCD_WIDTH * TAB5BOARD_LCD_HEIGHT
        * sizeof(uint16_t);
    esp_err_t result = esp_cache_msync((void *)framebuffer, framebuffer_size,
        ESP_CACHE_MSYNC_FLAG_DIR_C2M | ESP_CACHE_MSYNC_FLAG_UNALIGNED);
    if (result != ESP_OK) {
        return result;
    }

    /* The IDF frame ISR reads cur_fb_index, restarts the DMA on that buffer,
     * and only then reports the completion. If it can interleave with the
     * switch below, an ISR already past its read reports a completion while
     * the old buffer has been restarted -- so two completions are needed.
     *
     * When the ISR runs on this core, doing the drain and the switch with this
     * core's interrupts masked rules that interleaving out: every completion
     * counted afterwards comes from an ISR that read the new index, and it
     * fires exactly when the old buffer's last transfer ended. One completion
     * is then enough, which saves a whole panel frame per present. On any
     * other core we keep the conservative two. */
    bool same_core = display_isr_core == (int)xPortGetCoreID();
    present_events_needed = same_core ? 1 : 2;

    /* Once a switch is requested, neither the requested buffer nor the prior
     * scanout buffer is safe to infer after an error or timeout. */
    framebuffer_state_known = false;
    portENTER_CRITICAL(&present_lock);
    /* Start from a clean event count. Any completion posted after this point
     * is retained individually, even if multiple frames finish before the
     * task wakes up. */
    while (xSemaphoreTakeFromISR(frame_complete_semaphore, NULL) == pdTRUE) {
    }
    /* A one-line area: draw_bitmap only selects the buffer and writes back
     * that line, the full write-back already happened above. */
    result = esp_lcd_panel_draw_bitmap(dpi_panel, 0, 0,
        TAB5BOARD_LCD_WIDTH, 1, framebuffer);
    portEXIT_CRITICAL(&present_lock);
    if (result != ESP_OK) {
        return result;
    }
    present_pending = true;
    return ESP_OK;
}

esp_err_t tab5board_present_finish(void) {
    if (!present_pending) {
        return ESP_OK;
    }
    present_pending = false;
    /* The IDF ISR snapshots cur_fb_index before restarting DMA. An ISR already
     * in flight may report the old selection, so wait for both the selection
     * boundary and the following completion before reusing the previous
     * scanout buffer. The semaphore counts completions since present_begin(),
     * so if the caller did other work in between, these return immediately. */
    esp_err_t result = wait_for_display_event(frame_complete_semaphore, "frame selection");
    if (result == ESP_OK && present_events_needed > 1) {
        result = wait_for_display_event(frame_complete_semaphore,
            "frame-buffer completion");
    }
    if (result == ESP_OK) {
        framebuffer_state_known = true;
    }
    return result;
}

esp_err_t tab5board_present_framebuffer(const uint16_t *framebuffer) {
    esp_err_t result = tab5board_present_begin(framebuffer);
    if (result != ESP_OK) {
        return result;
    }
    return tab5board_present_finish();
}

esp_err_t tab5board_display_enabled(bool enabled) {
    if (!dpi_panel) {
        return ESP_ERR_INVALID_STATE;
    }
    /* The ST7121 vendor driver maps this to DISPON (0x29) / DISPOFF (0x28). */
    return esp_lcd_panel_disp_on_off(dpi_panel, enabled);
}