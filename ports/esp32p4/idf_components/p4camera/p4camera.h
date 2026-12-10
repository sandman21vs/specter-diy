/**
 * @file p4camera.h
 * @brief MIPI-CSI camera capture for the specter boards: Waveshare
 * ESP32-P4 4.3-C (OV5647/SC2336) and M5Stack Tab5 (SC202CS).
 */

#ifndef P4CAMERA_H
#define P4CAMERA_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "esp_err.h"

/** Sensor detectado no barramento SCCB. */
typedef enum {
    P4CAM_SENSOR_NONE = 0,
    P4CAM_SENSOR_OV5647,
    P4CAM_SENSOR_SC2336,
    P4CAM_SENSOR_SC202CS,
} p4camera_sensor_t;

/**
 * @brief Inicializa a camera em tons de cinza.
 *
 * Reusa o barramento I2C do board (p4board na Waveshare, tab5board na Tab5):
 * o SCCB da camera compartilha o bus com outros dispositivos -- touch na
 * Waveshare (GPIO 8/7), PI4IOE/touch na Tab5 (GPIO 31/32) -- e abrir um
 * segundo master bus nos mesmos pinos falha. Exige que o bus do board ja
 * exista: p4board_touch_init() na Waveshare, o display init na Tab5.
 */
esp_err_t p4camera_init(void);
void p4camera_deinit(void);

p4camera_sensor_t p4camera_sensor(void);
const char *p4camera_sensor_name(void);
void p4camera_size(uint16_t *width, uint16_t *height);

/** Etapa em que a ultima inicializacao parou -- diagnostico via Python. */
const char *p4camera_init_stage(void);

/** FourCC do formato de pixel escolhido. */
uint32_t p4camera_format(void);

/**
 * @brief Captura um quadro.
 *
 * Devolve ponteiro para o buffer mapeado do driver, valido ate a proxima
 * chamada de p4camera_capture() ou p4camera_release(). Nao copia.
 */
esp_err_t p4camera_capture(uint8_t **data, size_t *length);

/** Devolve o buffer ao driver. Obrigatorio depois de cada capture(). */
esp_err_t p4camera_release(void);

/**
 * @brief Captura um quadro e tenta decodificar um QR code.
 *
 * Converte para tons de cinza reduzindo por 2 no caminho: o sensor entrega
 * 1280x960, e decodificar 1,2 milhao de pixels custa caro sem ganho -- QR a
 * 640x480 sobra. O quadro e devolvido ao driver antes de retornar.
 *
 * @param payload   buffer de saida
 * @param capacity  tamanho de payload
 * @param length    bytes escritos
 * @return ESP_OK se decodificou, ESP_ERR_NOT_FOUND se nao havia QR legivel.
 */
esp_err_t p4camera_scan(uint8_t *payload, size_t capacity, size_t *length);

/**
 * @brief Start a new scan session from a clean state.
 *
 * Drops the frames waiting in the driver queue, which were exposed before the
 * call, and blanks the greyscale and preview buffers. Call it whenever a new
 * scan starts, so that a code read in an earlier session can neither be
 * decoded again nor show up in the preview. p4camera_capture() also drops
 * queued frames by itself after a pause longer than 300 ms.
 */
void p4camera_flush(void);

/** Dimensoes do buffer em tons de cinza usado pelo decodificador. */
void p4camera_gray_size(uint16_t *width, uint16_t *height);

/**
 * Previa da camera para a tela. Com a previa ligada, cada p4camera_scan()
 * tambem grava em *buffer o centro quadrado do quadro, reduzido para
 * width x height em RGB565 -- o formato do painel e do LVGL.
 *
 * O buffer e alocado na primeira chamada e nunca liberado: a tela pode
 * continuar apontando para ele depois que a camera parar. Chamadas seguintes
 * reaproveitam o mesmo buffer, entao o tamanho maximo e o da primeira.
 */
esp_err_t p4camera_preview_enable(uint16_t width, uint16_t height, uint16_t **buffer);
/** Para a previa e zera os buffers de previa e de tons de cinza, que podem
 * mostrar uma seed. Chamado quando a tela de leitura fecha. */
void p4camera_preview_disable(void);
/** Quantos quadros de previa ja foram gravados; muda a cada quadro novo. */
uint32_t p4camera_preview_frames(void);

#endif  // P4CAMERA_H
