# FAQ

### Is this official?

No. It is a fork of [cryptoadvance/specter-diy](https://github.com/cryptoadvance/specter-diy).
For a device to hold real funds, look at the original and its supported
hardware.

### Can I use it with real bitcoin?

Not yet. [Security](security.md) explains what is missing.

### Does it use Wi-Fi or Bluetooth?

No. The board has a radio chip, and the firmware keeps it in reset.

### Do updates keep my key?

No. Installing wipes the device. Restore the key from your recovery phrase.

### Can I update from the microSD card, like the original?

No. That needs the original's bootloader, which this port does not have. Use the
[web flasher](install.md).

### Does it run on other ESP32-P4 boards?

Not now. Screen, touch and camera are set up for this one.

### What if the device breaks?

Your recovery phrase works in any BIP-39 wallet. You need the words, the
passphrase if you used one and, for multisig, the wallet file.
