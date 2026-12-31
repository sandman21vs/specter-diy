// Waveshare ESP32-P4-WIFI6-Touch-LCD-4.3-C
//
// Derived from the upstream ESP32_GENERIC_P4 board. The differences that
// matter are all about being an air-gapped signer: no radio, ever.

#define MICROPY_HW_BOARD_NAME "Waveshare ESP32-P4 Touch LCD 4.3-C"
#define MICROPY_HW_MCU_NAME   "ESP32-P4"

// Board startup hook (components/p4board/startup.c). On ESP32-P4 v3.x it turns
// off the HP core bus timeout before anything touches PSRAM, then runs the
// port's default boardctrl_startup().
#define MICROPY_BOARD_STARTUP p4board_startup
void p4board_startup(void);

#if SPECTER_RELEASE
// Release build (P4_RELEASE=1): no console on any port. Whoever holds the cable
// could otherwise stop the app and read the keys of an unlocked device.
//   UART             the CH343 bridge, the connector marked UART
//   USB Serial/JTAG  the full-speed USB port of the chip
//   native USB       the other connector. Specter talks through the UART, so the
//                    whole USB stack is left out and that port only gives power.
#define MICROPY_HW_ENABLE_UART_REPL    (0)
#define MICROPY_HW_ESP_USB_SERIAL_JTAG (0)
#define MICROPY_HW_ENABLE_USBDEV       (0)
// Restart when the app ends, there is no console to fall back to
// (patches/micropython-no-console.patch).
#define MICROPY_HW_NO_REPL             (1)
#else
// The REPL arrives over the on-board CH343 USB-UART bridge, not native USB.
#define MICROPY_HW_ENABLE_UART_REPL (1)
#endif

// No radio. The P4 has none of its own; the companion ESP32-C6 is held in
// reset by p4board.radio_off(). Leaving these off keeps the radio stacks out
// of the firmware entirely rather than merely unused.
#define MICROPY_PY_NETWORK_WLAN (0)
#define MICROPY_PY_BLUETOOTH    (0)
#define MICROPY_PY_ESPNOW       (0)

// microSD on SDMMC. The board wires D0-D3/CLK/CMD to GPIO 39-44; the slot
// answers there (verified by probing with no card inserted). Reading and
// writing an actual card is still unverified -- see
// reports/kern-wave43-no-sdcard.md.
#define MICROPY_PY_MACHINE_SDCARD      (1)
#define MICROPY_HW_SDMMC_LDO_CHAN_ID   (4)
#define MICROPY_HW_SDMMC_DEFAULT_SLOT  (0)
#define MICROPY_HW_SDMMC_DEFAULT_WIDTH (4)

// Fiacao do slot microSD desta placa. Sem estes defines o driver cai no IOMUX
// padrao do slot 0, que nao corresponde a estes pinos -- o controlador sobe,
// responde, e nenhum cartao e encontrado.
//
// Valores de miketlk/specter-bootloader, lcd-4p3/board_config.h. O Kern nao
// expoe SD nesta placa (BSP_CAPS_SDCARD 0), ver
// reports/kern-wave43-no-sdcard.md.
#define MICROPY_HW_SDMMC_CLK (43)
#define MICROPY_HW_SDMMC_CMD (44)
#define MICROPY_HW_SDMMC_D0  (39)
#define MICROPY_HW_SDMMC_D1  (40)
#define MICROPY_HW_SDMMC_D2  (41)
#define MICROPY_HW_SDMMC_D3  (42)

#ifndef USB_SERIAL_JTAG_PACKET_SZ_BYTES
#define USB_SERIAL_JTAG_PACKET_SZ_BYTES (64)
#endif

// O usermod uhashlib registra o modulo `hashlib` e substitui o embutido, que
// so traz md5/sha1/sha256. Bitcoin precisa de sha512 (BIP32 usa HMAC-SHA512) e
// ripemd160 (enderecos). Desligar o embutido evita duas implementacoes
// disputando o mesmo nome.
#define MICROPY_PY_HASHLIB (0)

// LVGL draws and calls back into Python on the stack of the MicroPython task,
// and a tap that opens a screen nests all of it. With the default 16 KB the
// interface drafts came within 3 KB of the end, and running over it restarts
// the board. This comes out of internal RAM, which has several hundred KB free.
#define MICROPY_TASK_STACK_SIZE (32 * 1024)
