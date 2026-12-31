# Specter-DIY on ESP32-P4

Specter-DIY is open-source firmware that turns an off-the-shelf board into a
Bitcoin signing device. This is an **unofficial port** of it to the
[Waveshare ESP32-P4-WIFI6-Touch-LCD-4.3-C](parts.md): one board with a 4.3"
touchscreen, a camera for QR codes and a microSD slot. No soldering, no extra
parts.

The device holds the key and signs. A wallet app on your computer or phone, the
*coordinator*, shows balances and prepares transactions. The two talk over QR
codes, a microSD card or, if you turn it on, USB.

!!! danger "Not for real funds"
    This is a development build. There is no Secure Boot and no flash
    encryption, and nobody has audited the port. Use testnet and throwaway keys
    only. [What is missing](security.md).

[Install it from the browser](install.md){ .md-button .md-button--primary }
[Parts list](parts.md){ .md-button }

<div class="screens" markdown>
<figure markdown="span">
![The main menu, with a key loaded](img/main-menu.png)
<figcaption>The main menu, with a key loaded</figcaption></figure>
<figure markdown="span">
![A receiving address](img/address.png)
<figcaption>A receiving address</figcaption></figure>
<figure markdown="span">
![Checking a transaction before signing](img/tx.png)
<figcaption>Checking a transaction before signing</figcaption></figure>
</div>

## Where to start

1. Get [the board and a USB-C data cable](parts.md).
2. [Install the firmware](install.md) from Chrome, Edge or Brave.
3. [Choose a PIN](first-start.md) and [create a test key](use/keys.md).
4. [Connect a wallet app](use/connect.md), [receive](use/receive.md) testnet
   coins and [sign](use/sign.md) your first transaction.

The screens in this guide come from the device itself.
