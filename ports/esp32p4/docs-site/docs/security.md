# Security

!!! danger "Not for real funds"
    This port is a development build by one person. It was not reviewed by the
    Specter-DIY maintainers and never audited.

## What is missing

| | Status | What it means |
|---|---|---|
| Secure Boot | not enabled | someone with the board can install other firmware on it |
| Flash encryption | not enabled | someone with the board can read its storage, saved keys included |
| Console on the UART port | off, but still open up to v0.1.0-alpha.12 | in those versions a computer on that port can control the device. Do not plug it into one you do not trust, least of all with a key loaded |
| USB JTAG debugger of the chip | off once the firmware starts, but still on up to v0.1.0-alpha.12 | it gives access to the memory. It is on again in download mode |
| Randomness of new recovery phrases | fixed, but weak up to v0.1.0-alpha.12 | phrases generated with those versions should not hold real funds. See [Create or load a key](use/keys.md#generate-new-key) |
| Firmware signatures | none | the zips have checksums, not signatures |

The list of what has to change before real use is in the
[technical notes](https://github.com/sandman21vs/specter-diy/blob/esp32-p4-port/ports/esp32p4/README.md)
(in Portuguese).

## What is there

- The key never leaves the device, except in the exports you ask for.
- Wi-Fi and Bluetooth stay off: their chip is held in reset.
- USB for wallet apps is off until you turn it on.
- 10 PIN attempts, then the keys are erased.
- Every transaction is shown before it is signed.

## Good habits

- Trust the device screen, not the computer.
- Install only from this project's
  [flasher](https://sandman21vs.github.io/specter-diy/) or
  [releases](https://github.com/sandman21vs/specter-diy/releases).
- Nobody needs your recovery phrase to help you. Never post it.

How the original is designed:
[security model](https://github.com/sandman21vs/specter-diy/blob/esp32-p4-port/docs/security-model.md)
and [data storage](https://github.com/sandman21vs/specter-diy/blob/esp32-p4-port/docs/data-storage.md).
Parts of them, such as the bootloader, apply only to the original board.
