# What you need

## The board

**Waveshare ESP32-P4-WIFI6-Touch-LCD-4.3-C**
([product page](https://www.waveshare.com/esp32-p4-wifi6-touch-lcd-4.3.htm),
[Waveshare documentation](https://docs.waveshare.com/ESP32-P4-WIFI6-Touch-LCD-4.3)).
This is the only board this port supports.

| Part of the board | Used for |
|---|---|
| 4.3" touchscreen, 480×800 | everything you see and touch |
| Camera (OV5647) | scanning QR codes |
| microSD slot | transactions, wallet files, encrypted key backups |
| USB-C port marked **UART** | power and installing the firmware |
| The other USB-C port | talking to a wallet app over USB, off by default |
| 40-pin header | optional [smartcard hat](hardware/smartcard.md) or [NFC reader](hardware/nfc.md) |
| Wi-Fi and Bluetooth chip (ESP32-C6) | nothing: the firmware keeps it in reset |

Boards are sold with two generations of the chip, v0.x/v1.x and v3.x. Both
work, each with its own build. The [web flasher](install.md) detects which one
you have.

## Also needed

- A USB-C **data** cable. Charge-only cables do not work.
- A desktop computer with Chrome, Edge or Brave, to install the firmware.

## Optional

| Part | What it adds |
|---|---|
| microSD card, FAT32 | moving transactions and backups without QR codes |
| [Smartcard hat](hardware/smartcard.md) and a JavaCard | keeps the key on a smartcard |
| [NFC reader](hardware/nfc.md) and blank cards | an encrypted key backup on an NFC card |
