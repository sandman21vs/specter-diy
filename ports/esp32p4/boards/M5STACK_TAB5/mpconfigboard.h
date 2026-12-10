// M5Stack Tab5 (ESP32-P4, painel MIPI-DSI 720x1280)
//
// Derivado da Waveshare ESP32-P4-WIFI6-Touch-LCD-4.3-C. As diferencas que
// importam continuam as de um assinante airgapped: sem radio, nunca.

#define MICROPY_HW_BOARD_NAME "M5Stack Tab5"
#define MICROPY_HW_MCU_NAME   "ESP32P4"

// Hook de partida do board, chamado pelo app_main do MicroPython antes de
// criar a mp_task. Vem do componente tab5board (fase posterior do port): port
// do fix da Waveshare (components/p4board/startup.c) -- no ESP32-P4 v3.x
// desliga o timeout de bus DBUS/IBUS do core HP antes de qualquer acesso a
// PSRAM, senao um load/store lento estoura o timeout e vira access fault (a
// PSRAM da Tab5 roda a 200 MHz). Em v0.x/v1.x e no-op. Depois chama o
// boardctrl_startup() padrao do port.
#define MICROPY_BOARD_STARTUP tab5board_startup
void tab5board_startup(void);

// Habilita o REPL por UART (mesmo padrao do ESP32_GENERIC_P4).
#define MICROPY_HW_ENABLE_UART_REPL (1)

// Sem radio. O P4 nao tem radio propio; o ESP32-C6 da placa fica fora do
// build (alvo airgapped). Desligar isto mantem as stacks de radio fora do
// firmware em vez de apenas nao usar.
#define MICROPY_PY_NETWORK_WLAN (0)
#define MICROPY_PY_BLUETOOTH    (0)
#define MICROPY_PY_ESPNOW       (0)

// microSD do Tab5 e um barramento SPI dedicado, iniciado explicitamente pelo
// Python: machine.SDCard(slot=2, miso=39, mosi=44, sck=43, cs=42). Por isso
// nao ha defines MICROPY_HW_SDMMC_* nem de slot padrao -- o so nao e SDMMC
// (diferente da Waveshare, onde o slot SDMMC precisa dos pinos no board).
#define MICROPY_PY_MACHINE_SDCARD (1)

#ifndef USB_SERIAL_JTAG_PACKET_SZ_BYTES
#define USB_SERIAL_JTAG_PACKET_SZ_BYTES (64)
#endif

// Desliga o modulo `random` (PRNG de software), que a wallet airgapped nao
// usa. A entropia criptografica nao e afetada: os.urandom continua vindo do
// TRNG do hardware do P4.
#define MICROPY_PY_RANDOM (0)

// O usermod uhashlib registra o modulo `hashlib` e substitui o embutido, que
// so traz md5/sha1/sha256. Bitcoin precisa de sha512 (BIP32 usa HMAC-SHA512) e
// ripemd160 (enderecos). Desligar o embutido evita duas implementacoes
// disputando o mesmo nome.
#define MICROPY_PY_HASHLIB (0)