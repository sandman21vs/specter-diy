# Sign a transaction

1. Create the transaction in your app and show it as a QR code, or save the
   PSBT file to a microSD card.
2. On the device, choose **Scan QR code** or **Open SD card file**. Animated
   codes are read frame by frame, just hold still.
3. Check everything on the **device** screen, then tap **Confirm**.
4. Scan the code on the device with your app. Tap it to enlarge it. With a
   microSD card, the signed file is written next to the original.
5. Send the transaction from the app.

<div class="screens" markdown>
<figure markdown="span">
![Amount, address and fee](../img/tx.png)
<figcaption>Amount, address and fee</figcaption></figure>
<figure markdown="span">
![All inputs and outputs](../img/tx-details.png)
<figcaption>All inputs and outputs</figcaption></figure>
<figure markdown="span">
![The signed transaction](../img/tx-signed.png)
<figcaption>The signed transaction</figcaption></figure>
</div>

## What to check

- **The address** you are paying, all of it, against the original source.
- **The amount** and **the fee**. Amounts are exact to the satoshi.
- **The change.** Change that goes back to your own wallet is left out of the
  first page. **Show detailed information** lists it, with the wallet's name.
- **Warnings.** Do not sign if the device mentions an unknown wallet, mixed
  inputs or invalid change and you do not know why.

Tap **Cancel** if anything looks wrong. Nothing is signed until you confirm.
