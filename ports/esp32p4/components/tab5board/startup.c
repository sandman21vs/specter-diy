// Hook de partida do board, chamado pelo app_main do MicroPython antes de
// criar a mp_task (MICROPY_BOARD_STARTUP em mpconfigboard.h).

#include "sdkconfig.h"
#include "tab5board.h"

#if CONFIG_ESP32P4_REV_MIN_FULL >= 300
#include "soc/hp_system_reg.h"
#include "soc/soc.h"
#endif

void boardctrl_startup(void);

// No ESP32-P4 v3.x um load ou store do core pela PSRAM pode passar do bus
// timeout (65535 ciclos, o maximo do registrador). O acesso terminaria, mas o
// timeout o transforma em access fault, e como o erro de barramento e
// assincrono nesse core nao ha como repetir. A PSRAM da Tab5 roda a 200 MHz
// (sdkconfig.board), entao o cuidado vale igual ao da Waveshare: desligamos o
// timeout do core HP. Em v0.x/v1.x vira no-op.
static void tab5board_bus_timeout_disable(void) {
#if CONFIG_ESP32P4_REV_MIN_FULL >= 300
    REG_CLR_BIT(HP_SYSTEM_CORE_DBUS_TIMEOUT_REG, HP_SYSTEM_CORE_DBUS_TIMEOUT_EN);
    REG_CLR_BIT(HP_SYSTEM_CORE_IBUS_TIMEOUT_REG, HP_SYSTEM_CORE_IBUS_TIMEOUT_EN);
#endif
}

void tab5board_startup(void) {
    tab5board_bus_timeout_disable();
    // Partida padrao do port esp32: NVS e deteccao do tamanho da flash.
    boardctrl_startup();
}