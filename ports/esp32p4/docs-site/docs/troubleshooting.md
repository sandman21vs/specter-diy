# Troubleshooting

## Installing

| Problem | What to do |
|---|---|
| No serial port in the list | use the port marked **UART** and a data cable |
| **Connect** fails | close other programs that use the port, hold **BOOT**, tap **RST**, release **BOOT**, try again |
| The browser says serial is not supported | use Chrome, Edge or Brave on a computer |
| "This build will not boot" | the zip is for the other chip revision; leave **Auto-detect** on |
| Black screen after installing | unplug it, wait a few seconds, plug it in again; then install again |

## Using it

| Problem | What to do |
|---|---|
| A QR code does not scan | raise the screen brightness, avoid reflections, move the device slowly closer and away. For large animated codes, choose a lower density in the app |
| The app shows other addresses | compare the network, the wallet type and the passphrase |
| "Unknown wallet" when signing | the transaction belongs to another key, passphrase or network, or a multisig wallet that was [not added yet](use/connect.md#multisig) |
| The microSD card is not found | format it as FAT32 and check **Device settings → Communication → SD card** |
| The PIN words changed | the device was wiped or updated, or it is not yours. Do not enter your phrase before you know which |

## Still stuck?

[Open an issue](https://github.com/sandman21vs/specter-diy/issues) with the
version, the chip revision the flasher shows and what you did. Never include a
recovery phrase or a PIN. Report problems with this port here, not to the
original Specter-DIY project.
