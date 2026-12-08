/**
 * @file board_config.h
 * @brief M5Stack Tab5 pin and panel constants.
 *
 * Ported from the standalone Tab5 port (tab5/usermods/udisplay_tab5/):
 * tab5_dsi.c (panel + backlight + PI4IO LCD_RST), tab5_i2c.c (shared I2C0
 * bus), tab5_touch.c (ST TDDI) and platform_tab5.py / src/wlan.py (PI4IOE2
 * expander register map and the WLAN_PWR_EN radio cut). The two PI4IOE
 * expander addresses (0x43 for the panel reset, 0x44 for power/radio) and the
 * expander register map are kept exactly as the standalone port had them.
 */

#ifndef TAB5BOARD_BOARD_CONFIG_H
#define TAB5BOARD_BOARD_CONFIG_H

#include <stdbool.h>

#include "driver/gpio.h"

#define TAB5BOARD_NAME "M5Stack Tab5"

/* Panel: ST7121 over MIPI DSI. The controller is 1280x720 native; the Tab5
 * drives it 720x1280 (portrait), RGB565, 2 DSI lanes. */
#define TAB5BOARD_LCD_WIDTH                 720U
#define TAB5BOARD_LCD_HEIGHT                1280U
#define TAB5BOARD_LCD_DPI_CLOCK_MHZ         70U
#define TAB5BOARD_LCD_DSI_LANES             2U
#define TAB5BOARD_LCD_DSI_LANE_BITRATE_MBPS 965U
#define TAB5BOARD_LCD_DSI_LDO_CHANNEL       3
#define TAB5BOARD_LCD_DSI_LDO_MV            2500

#define TAB5BOARD_LCD_HSYNC_BACK_PORCH   40U
#define TAB5BOARD_LCD_HSYNC_PULSE_WIDTH  2U
#define TAB5BOARD_LCD_HSYNC_FRONT_PORCH  40U
#define TAB5BOARD_LCD_VSYNC_BACK_PORCH   24U
#define TAB5BOARD_LCD_VSYNC_PULSE_WIDTH  20U
#define TAB5BOARD_LCD_VSYNC_FRONT_PORCH  200U

/* Backlight: LEDC PWM on GPIO 22 (BSP_LCD_BACKLIGHT). 12-bit / 5 kHz as in
 * the standalone port; the standalone port had no output inversion. The LEDC
 * timer/channel are an implementation detail and live in display.c. */
#define TAB5BOARD_LCD_BACKLIGHT_GPIO     GPIO_NUM_22
#define TAB5BOARD_LCD_BACKLIGHT_INVERTED false
#define TAB5BOARD_BACKLIGHT_DUTY_MAX     4095U  /* 12-bit */
#define TAB5BOARD_BACKLIGHT_FREQ_HZ      5000U

/*
 * Shared I2C0 bus (Tab5 "SYS I2C"): SDA=GPIO31, SCL=GPIO32, 400 kHz. One bus
 * carries the ST TDDI touch (0x55), both PI4IOE expanders (0x43/0x44) and the
 * INA226 fuel gauge (0x41). machine.I2C(0) cannot coexist with the new I2C
 * master driver, so every device on these pins goes through this component.
 */
#define TAB5BOARD_I2C_PORT            0
#define TAB5BOARD_I2C_SDA_GPIO        GPIO_NUM_31
#define TAB5BOARD_I2C_SCL_GPIO        GPIO_NUM_32
#define TAB5BOARD_I2C_FREQUENCY_HZ    400000U
/*
 * Register-pointer transactions on the shared bus. The TDDI shares the
 * controller with the panel and sometimes stretches SCL while busy, so a
 * transaction queued behind one can wait tens of ms; 50 ms tolerates that
 * without blocking a diagnostic read for long (the standalone port used 10 ms
 * for these reads and 30 ms per attempt for the touch).
 */
#define TAB5BOARD_I2C_TIMEOUT_MS      50

/* Touch: ST TDDI integrated in the ST7121/ST7123 display IC (not a standalone
 * GT911). 16-bit big-endian registers; a 70-byte report read (10 points x 7
 * bytes) clears the with_coord bit so the controller advances. */
#define TAB5BOARD_TOUCH_I2C_ADDRESS       0x55u
#define TAB5BOARD_TOUCH_FW_VERSION_REG    0x0000u
#define TAB5BOARD_TOUCH_ADV_INFO_REG      0x0010u
#define TAB5BOARD_TOUCH_WITH_COORD_BIT    (1u << 3)
#define TAB5BOARD_TOUCH_REPORT_COORD_REG  0x0014u
#define TAB5BOARD_TOUCH_POINT_VALID_BIT   (1u << 7)
#define TAB5BOARD_TOUCH_MAX_POINTS        10u
#define TAB5BOARD_TOUCH_POINT_BYTES       7u
#define TAB5BOARD_TOUCH_REPORT_BYTES      \
    (TAB5BOARD_TOUCH_MAX_POINTS * TAB5BOARD_TOUCH_POINT_BYTES)
#define TAB5BOARD_TOUCH_TIMEOUT_MS        30
#define TAB5BOARD_TOUCH_MAX_ATTEMPTS      3
/* Consecutive dead samples before a stale press is force-released (~300 ms at
 * the 30 ms poll period). */
#define TAB5BOARD_TOUCH_MAX_FAILED_SAMPLES 10

/*
 * PI4IOE IO expanders on I2C0. The standalone port resolved two distinct
 * chips: 0x43 is the PI4IOE5V64xx that owns the reset lines (LCD_RST on
 * bit4/G4, TDDI_RST on bit5, CAM_RST on bit6 -- the Tab5 camera reset, held
 * HIGH by the display init sequence) and is sequenced during display init;
 * 0x44 is the PI4IOE5V6408-2 that owns power/charging/radio (P0 WLAN_PWR_EN,
 * P3 USB 5 V, P6 CHG_STAT, P7 CHG_EN). See expander.c.
 */
#define TAB5BOARD_PI4IO_ADDR         0x43u  /* panel reset (LCD_RST/TDDI_RST) */
#define TAB5BOARD_PIOE2_ADDR         0x44u  /* power / charge / radio */
#define TAB5BOARD_PI4IO_TIMEOUT_MS   50

/* PI4IOE5V6408 register map (M5 Tab5 BSP). */
#define TAB5BOARD_PI4IO_REG_CHIP_RESET 0x01u
#define TAB5BOARD_PI4IO_REG_IO_DIR     0x03u
#define TAB5BOARD_PI4IO_REG_OUT_SET    0x05u
#define TAB5BOARD_PI4IO_REG_IN         0x06u
#define TAB5BOARD_PI4IO_REG_OUT_H_IM   0x07u
#define TAB5BOARD_PI4IO_REG_PULL_EN    0x0Bu
#define TAB5BOARD_PI4IO_REG_PULL_SEL   0x0Du

/* Radio: WLAN_PWR_EN is PIOE2 (0x44) output P0, the output latch at register
 * 0x05 bit 0, active-high. Clearing it cuts the ESP32-C6's 3.3 V rail. */
#define TAB5BOARD_RADIO_WLAN_PWR_BIT  0

#endif  // TAB5BOARD_BOARD_CONFIG_H