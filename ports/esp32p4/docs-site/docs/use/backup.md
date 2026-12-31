# Save and back up the key

The recovery phrase on paper is the backup. What follows saves typing; it does
not replace the paper.

<div class="screens" markdown>
<figure markdown="span">
![Settings → Flash & SD card storage](../img/storage.png)
<figcaption>Settings → Flash & SD card storage</figcaption></figure>
</div>

| Where | How | Who can read it |
|---|---|---|
| Internal storage | **Save key**, then *Internal flash* | this device, with the PIN |
| microSD card | **Save key**, then *SD card* | **only this device**: the file is encrypted with a secret that is erased when the device is wiped or updated |
| [NFC card](../hardware/nfc.md) | **Settings → Save key to NFC card** | anyone with the card and its password |
| [Smartcard](../hardware/smartcard.md) | the menu becomes *Smartcard storage* | the card, with its PIN |

!!! warning
    On this port the internal storage is not protected against someone who opens
    the device or reads the chip. See [Security](../security.md).

## See the words again

**Settings → Show recovery phrase**. From there the phrase can also be shown as
a SeedQR to copy onto paper. Mind who and what can see the screen.

## Practice

Before a key matters, wipe the device and restore the key from your paper. It is
the only way to know the backup works.
