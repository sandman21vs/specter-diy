# Create or load a key

After the PIN the device has no key loaded. A key you do not
[save](backup.md) is forgotten when the device is turned off, and you load it
again next time.

<div class="screens" markdown>
<figure markdown="span">
![The first menu. "Load key" shows up once a key is saved](../img/start.png)
<figcaption>The first menu. "Load key" shows up once a key is saved</figcaption></figure>
<figure markdown="span">
![A new recovery phrase](../img/generate.png)
<figcaption>A new recovery phrase</figcaption></figure>
</div>

## Generate new key

1. Tap **Generate new key**. The camera opens: point it at something with many
   details and take the picture. It adds randomness to the key and is not saved.
   If the picture is too dark or plain, the device asks for another one.
2. For 24 words, turn on **Use 24 words**. The line **Randomness** shows what was
   used for these words.
3. Write the words down on paper, in order. They are the only way to get the
   key back if the device is lost or wiped.
4. Tap **Done**.

You can tap a word to change it, for example to use words you drew yourself.
The last word is a checksum and is corrected for you.

!!! danger
    Never type a recovery phrase into a computer or a phone, never photograph
    it, and never use one you saw on a screenshot, including the ones here.

!!! warning "Made with v0.1.0-alpha.12 or earlier?"
    Those versions used weaker randomness. Do not keep real funds on a phrase
    they generated. An update does not repair it: create a new one and move the
    funds. Phrases you imported from elsewhere are not affected.

## Enter recovery phrase

<div class="screens" markdown>
<figure markdown="span">
![Type the first letters and tap the suggestion](../img/enter-done.png)
<figcaption>Type the first letters and tap the suggestion</figcaption></figure>
</div>

Works with 12 to 24 words. **Done** is available once the checksum is right; if
it is not, check each word against your paper.

## Import recovery phrase

<div class="screens" markdown>
<figure markdown="span">
![Two ways to import](../img/import.png)
<figcaption>Two ways to import</figcaption></figure>
</div>

- **Scan QR code** reads a [SeedQR](https://github.com/SeedSigner/seedsigner/blob/dev/docs/seed_qr/README.md),
  a Compact SeedQR or the words as plain text.
- **Open SD card file** reads a text file with the words.

The device shows the words before using them. Compare them and tap
**Confirm**.

## Load key

Opens a key you [saved earlier](backup.md) on the device or on a microSD card.

## Passphrase

With a key loaded, **Settings → Enter passphrase** adds a BIP-39 passphrase.
Each passphrase opens a different wallet, and none is ever "wrong": a typing
mistake opens an empty wallet. The passphrase is never stored, so enter it
again after every start.

<div class="screens" markdown>
<figure markdown="span">
![Entering a passphrase](../img/passphrase.png)
<figcaption>Entering a passphrase</figcaption></figure>
</div>

