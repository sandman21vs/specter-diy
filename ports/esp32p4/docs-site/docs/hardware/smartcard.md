# Smartcard hat

With the **SEC1210 Smartcard Hat** by CryptoGuide, the key can live on a
smartcard instead of on the board.

![Smartcard hat V1.0.9, top view](../img/smartcard-hat-v109.jpg){ width=480 }

## What to get

- The hat, [ready-made](https://cryptoguide.tips/shop/) or from its
  [design files](https://github.com/3rdIteration/seedsigner/tree/dev/electronics/SmartcardHat).
- A JavaCard with the Specter applet (MemoryCard) from
  [specter-javacard](https://github.com/cryptoadvance/specter-javacard). Other
  cards are detected but cannot be used.

## Set the hat up for this board

!!! warning "The hat ships wired for a Raspberry Pi"
    On this board that wiring lands on the pins used to install the firmware.
    Change the resistors before plugging it in.

On V1.0.9 and later: **R47 and R48 fitted, R44 and R45 left empty.**

![Hat set up for the ESP32-P4: R47 and R48 fitted, R44 and R45 empty](../img/smartcard-hat-v109-esp32p4.jpg)

Older hats need two wires instead. The pins and pictures are in the
[wiring notes](https://github.com/sandman21vs/specter-diy#fitting-the-hat-for-the-esp32-p4).

On a battery, the hat keeps using power with the board switched off. Two small
solder changes [avoid that](https://github.com/sandman21vs/specter-diy#turning-the-hat-off-with-the-board-optional).

## Use it

1. Insert the card and power the board. The device finds the card at boot.
2. Choose or enter the PIN. It now belongs to the card.
3. **Settings → Smartcard storage** saves, loads or deletes the key.

When saving, *Encrypt* ties the key to this device: another device cannot read
it, and neither can this one after a wipe or an update.

The same card also works, experimentally, through some
[NFC readers](nfc.md#smartcard-over-nfc).
