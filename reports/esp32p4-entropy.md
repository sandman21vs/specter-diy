# Randomness of new recovery phrases on the ESP32-P4

What was measured on 2026-12-31, how, and what it does not show. The design is
in [docs/security-model.md](../docs/security-model.md).

Boards: Waveshare ESP32-P4-WIFI6-Touch-LCD-4.3 with chip v1.3, and with chip v3.2
plus a smartcard reader. The scripts ran on development builds, because release
builds have no console. Both builds contain the same Python code.

## 1. The generator without its noise source

The ESP-IDF bootloader switches the ADC off before the app starts
([esp-idf#19637](https://github.com/espressif/esp-idf/issues/19637)), and the app
did not switch it on again. On v3.2, reading after a reset of the generator:

| | Source off (before) | Source on |
|---|---|---|
| First 32-bit word after 3000 resets | 102 different values | 3000 different values |
| 16 words after each of 60 resets, values seen more than once | 56 of 853 | 2 of 935 |

On v1.3 simple tests saw no difference. That is no proof of a good source: they
can't tell a pseudo-random sequence from noise.

## 2. The ADC offset

`bootloader_random_enable()` sets a fixed ADC offset of 2166. On the v1.3 board
the sampled signal is then 14 steps above zero. With an offset of 2200 or more
every sample is 0 and there is no noise. This is the likely cause of an
`ESP_ERR_INVALID_STATE` that this board showed once at power on. We could not
repeat the error. It did not come back after the change.

With an offset of 1500 the signal is about 560 steps above zero (750 on v3.2),
with the same noise. If no noise arrives, 1000 and 2000 are tried, then the
request fails. Tested with offsets that give no noise: with one or two of them
the next one is used, with three there is an error and no phrase.

## 3. How much noise arrives

Min-entropy, with our own code after the estimators of NIST SP 800-90B (most
common value, Markov, tuples, lag and context prediction). The lowest result
counts. This is an estimate and not a certification. It also assumes that the
chip makes good use of its ADC noise, which can't be seen from outside.

| | v1.3 | v3.2 |
|---|---|---|
| ADC noise, bits per sample | 0.94 | 0.67 |
| ADC noise per 32-byte request | ~160 bits | ~115 bits |
| **Chip, five requests for 24 words** | **~800 bits** | **~575 bits** |
| Camera, first picture known to the attacker | ~7000 bits | ~4300 bits |
| Microphone, the other one known to the attacker | ~2800 bits | ~2000 bits |

- Of the camera only one pixel in 256 was counted. Each picture and the sound are
  hashed to 256 bits before they go into the pool.
- Touches and the smartcard were not measured and are not counted.
- 24 words need 256 bits, so the chip alone is enough.

## 4. Is every source really used?

A source can exist in the code and never reach the key. To rule that out, new
phrases were made through the real menu with a simulated finger, and the raw
readings were recorded: every touch, both picture hashes, the sound, the
smartcard answers and every answer of the chip. A separate program on a computer
then calculated the words from these readings alone.

| | v1.3 | v3.2 |
|---|---|---|
| Sources used | chip, touch, camera, mic | the same and smartcard |
| Phrases that match | 3 of 3 (one with 24 words) | 3 of 3 |
| Words change if one source is left out | yes, for each source | yes, for each source |
| Readings seen twice | none | none |

The pictures were hashed on the board, since they are too large for the serial
port.

## 5. One source at a time, and failures

| Test | Result |
|---|---|
| Only the chip varies | 300 different phrases of 300, on both boards |
| Only the microphones vary | 30 of 30, on both boards |
| Only the camera varies | 5 of 5, on both boards |
| Only the smartcard varies | 30 of 30 |
| Chip answers only zeros | no phrase, whatever the other sources give |
| Dark picture | refused |
| QR import right after a new phrase (v3.2) | 2 of 2, one with the camera still open |
| Power cut and switched on again, by hand, several times | starts normally, on both boards |
| Battery reading after a request | up to 35 mV lower at the pin, normal again after 0.2 s |

## Not tested

- The STM32F469 board and the simulator.
- QR import after a new phrase on v1.3.
- Heat and cold.
