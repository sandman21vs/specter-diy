# Receive bitcoin

<div class="screens" markdown>
<figure markdown="span">
![Wallets. "Default" is created for you](../img/wallets.png)
<figcaption>Wallets. "Default" is created for you</figcaption></figure>
<figure markdown="span">
![Address, wallet type and index](../img/address.png)
<figcaption>Address, wallet type and index</figcaption></figure>
</div>

1. Open **Wallets** and choose the wallet. *Default* is a Native SegWit,
   single-key wallet.
2. Use the arrows to reach the address number your app shows.
3. **Compare the address on the device with the one in the app**, all of it. A
   compromised computer can show someone else's address.
4. Give the address to the sender.

## Verify by scanning

If the app shows the address as a QR code, choose **Scan QR code** on the main
menu. The device opens the address only if it belongs to one of your wallets on
the current network, and shows the wallet and the address number.

Most apps show only the address, without its number. The device then checks the
first 100 receiving and change addresses of your wallets, and asks before it
goes on. If it does not find the address, look whether the right key, passphrase
and network are loaded, and do not use the address until you know whose it is.
Up to v0.1.0-alpha.12 only a QR code with the number works
(`bitcoin:<address>?index=<n>`, as Specter Desktop shows).
