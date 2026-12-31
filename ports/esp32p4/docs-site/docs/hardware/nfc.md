# NFC reader

!!! warning "Experimental"
    It works on the board, but has had little use and no security review. Keep
    another backup.

A reader lets you save the recovery phrase to an NFC card, encrypted with a
password, and load it back.

## Which reader

| | [M5Stack RFID Unit 2](https://docs.m5stack.com/en/unit/rfid2) | PN532 module V3 | RFID-RC522 |
|---|---|---|---|
| Key backup | works | works with MIFARE Classic, NTAG not tried | reads cards; writing not tried on the board |
| Specter smartcard | works, needs the exact spot | works | does not work |
| Wires | 4 | 4 | 7 |

For the smartcard, get a PN532. For backups only, the RFID Unit 2 is the one
with the most use so far.

## Wiring

For the RFID Unit 2 and the PN532:

| Reader | Board |
|---|---|
| SDA | GPIO7 |
| SCL | GPIO8 |
| VCC | **3V3**, never 5 V |
| GND | GND |

On the PN532, set the small switch to **I2C** before powering it. The RC522
wiring is in the
[detailed notes](https://github.com/sandman21vs/specter-diy#wiring).

## Turn it on

1. **Device settings → Communication → NFC card reader**.
2. **Test the reader**, with a card on it. The test only reads.
3. **Enable NFC**.

Then **Settings → Save key to NFC card** saves the key, and **Load key from NFC
card**, on the first menu, loads it.

## Cards

- **Work:** MIFARE Classic 1K and 4K, NTAG213, NTAG215, NTAG216, as cards, fobs,
  stickers or rings.
- **Do not work:** MIFARE Ultralight, DESFire, bank cards, 125 kHz fobs.

Use a blank one, because saving replaces what is on it. The password is the
only protection: anyone who gets near the card can copy it and try passwords,
so choose a long one. The passphrase is not on the card.

## Smartcard over NFC

A smartcard with the Specter applet can be read by the RFID Unit 2 or the PN532
instead of the [hat](smartcard.md). Turn it on with **Use the smartcard over
NFC** in the same menu and restart. Details in the
[notes](https://github.com/sandman21vs/specter-diy#smartcard-over-nfc-experimental).
