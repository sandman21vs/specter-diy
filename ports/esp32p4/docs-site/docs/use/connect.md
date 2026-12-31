# Connect a wallet app

The app needs your **master public key** (xpub). With it the app sees your
balance and prepares transactions, but it cannot spend.

[Sparrow](https://sparrowwallet.com/) and
[Specter Desktop](https://specter.solutions/desktop/) were tested with this
port. Other apps that support Specter-DIY or PSBTs over QR should work too.

1. On the device, check that **Settings → Switch network** matches the app.
2. Open **Master public keys → Single key**.
3. In the app, add a new hardware wallet or airgapped signer, choose
   Specter-DIY if it is listed, and scan the QR code.
4. Compare the first [receiving address](receive.md) in the app with the one on
   the device.

<div class="screens" markdown>
<figure markdown="span">
![Which key to export](../img/xpubs.png)
<figcaption>Which key to export</figcaption></figure>
<figure markdown="span">
![The key as a QR code. Tap it to enlarge](../img/xpub-qr.png)
<figcaption>The key as a QR code. Tap it to enlarge</figcaption></figure>
</div>

**Save to SD** writes the key to a file instead.

An xpub cannot spend, but whoever has it can see all your addresses. Share it
only with your own app.

## Multisig

1. Export the key under **Master public keys → Multisig** and add it to the
   multisig wallet in the app, together with the other signers.
2. Export the finished wallet from the app as a QR code or a file.
3. Open it on the device with **Scan QR code** or **Open SD card file**, check
   the policy and the keys, and confirm.

The device only signs for wallets it knows, so this last step is needed. The
formats are in the
[communication notes](https://github.com/sandman21vs/specter-diy/blob/esp32-p4-port/docs/communication.md).

## USB

USB is off. Turn it on in **Device settings → Communication → USB
communication** and connect the port that is **not** marked UART. It works with
Specter Desktop and HWI. The port marked UART works too since the version after
v0.1.0-alpha.12, but Specter Desktop does not look for the device there yet. On
Linux, set up the
[udev rules](https://github.com/sandman21vs/specter-diy/blob/esp32-p4-port/udev/README.md).
QR codes keep the device disconnected, so prefer them.
