# Interface test

Two people are designing a new interface for Specter-DIY. The test build has
both drafts and the classic interface in one firmware, so you can compare them
on the real device. Keys, wallets and signing are the same code in all three.

<div class="screens" markdown>
<figure markdown="span">
![V1, the classic one](img/start.png)
<figcaption>V1, the classic one</figcaption></figure>
<figure markdown="span">
![Marco (k9ert)](img/marco-start.png)
<figcaption>Marco (k9ert)</figcaption></figure>
<figure markdown="span">
![Schnuartz](img/schnuartz-start.png)
<figcaption>Schnuartz</figcaption></figure>
</div>

The drafts come from [k9ert/specter-playground](https://github.com/k9ert/specter-playground)
and [Schnuartz/specter-playground](https://github.com/Schnuartz/specter-playground).

## Try it

1. In the [web flasher](https://sandman21vs.github.io/specter-diy/), choose
   **Interface test**. If it is greyed out, no test is running now.
2. The device starts with the classic interface. To switch, open **Device
   settings → Interface**; in the drafts it is **User Preferences →
   Interface**.
3. The device restarts. A key that was not saved has to be entered again.

Testnet and throwaway keys only.

## Tell me what you think

[Send feedback](https://github.com/sandman21vs/specter-diy/issues/new?template=interface-feedback.yml){ .md-button .md-button--primary }

A few ideas of what to try in each: create a key, find a receiving address, sign
a testnet transaction, change the network. Where did you get stuck?
