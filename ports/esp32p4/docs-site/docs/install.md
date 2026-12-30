# Install the firmware

[Open the web flasher](https://sandman21vs.github.io/specter-diy/){ .md-button .md-button--primary }

!!! warning "Installing wipes the board"
    Everything stored on it is erased, also when you update. Have your recovery
    phrase written down first. Keys on a smartcard, a microSD or an NFC card
    are not touched, but **encrypted** files on the microSD and keys saved to a
    smartcard as *Encrypt* can only be read by the device that wrote them, and
    not after a wipe.

1. Plug the board into its **UART** USB-C port.
2. Open the [web flasher](https://sandman21vs.github.io/specter-diy/) in
   Chrome, Edge or Brave on a computer.
3. Pick a version:
    - **Current version**: the latest release.
    - **Interface test**: the same wallet with [three interfaces](interfaces.md)
      to compare. It is offered only while a test is running.
    - **Nightly**: the newest code, built automatically every time a change
      goes in. Nobody has tried it on a board, so expect problems. Testnet only.
4. Check the version to be installed, tick the acknowledgement, click
   **Connect** and choose the serial port. The page reads the chip revision and
   picks the right build.
5. Click **Flash**. It takes a few minutes.
6. The board restarts and asks you to [choose a PIN](first-start.md).

If **Connect** fails, hold **BOOT**, tap **RST**, release **BOOT** and try
again. More in [Troubleshooting](troubleshooting.md).

## Install a downloaded release

Get the zip for your chip from the
[releases page](https://github.com/sandman21vs/specter-diy/releases):

| Chip revision | File name |
|---|---|
| v0.x / v1.x | `specter-diy-wave_43-….zip` |
| v3.x | `specter-diy-wave_43_v3-….zip` |

Load it in the flasher under **Custom ZIP bundle**, or unpack it and use
[esptool](https://github.com/espressif/esptool):

```bash
esptool.py --chip esp32p4 write_flash 0x2000 bootloader.bin 0x8000 partition-table.bin 0x10000 specter-diy.bin 0x410000 storage-reset.bin
```

`SHA256SUMS.txt` inside the zip has the checksums.

## Build it yourself

See [Build and flash](https://github.com/sandman21vs/specter-diy#build-and-flash)
in the repository.
