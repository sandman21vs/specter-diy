# Components and assembly

How to build the [Specter 2 smartcard case](README.md): what to buy, what to
print, how to wire it and how to put it together.

[Watch the assembly (video)](images/montagem.mp4)

## Components

![Exploded view with numbers](images/componentes.png)

| # | Part | Qty | Details |
|---|---|---|---|
| 1 | Waveshare ESP32-P4-WIFI6-Touch-LCD-4.3-**C** | 1 | the C version comes with the OV5647 camera ([Waveshare](https://docs.waveshare.com/ESP32-P4-WIFI6-Touch-LCD-4.3)) |
| 2 | Female SMT socket, **2x5**, 2.54 mm pitch, plastic 3.5 mm high | 1 | **optional** (NFC); 3.9 mm in total, open on both sides so that the pins go through ([the one I bought](https://www.aliexpress.com/item/1005003263426999.html), choose 2x5P) |
| 3 | Chassis | 1 | printed; holds the battery and the card reader |
| 4 | 3.7 V lithium battery, size 504050 | 1 | up to 5 x 40 x 52 mm, protected, MX1.25 2-pin plug |
| 5 | Male header, 2x20, 2.54 mm pitch | 1 | pins 11.55 mm long in total, plastic body 2.54 mm; two 1x20 strips side by side also work |
| 6 | SEC1210 Smartcard Hat | 1 | V1.0.9 or later, [ready-made](https://cryptoguide.tips/shop/) or from the [design files](https://github.com/3rdIteration/seedsigner/tree/dev/electronics/SmartcardHat) |
| 7 | Button strip | 1 | printed; reset, boot and power |
| 8 | M5Stack [RFID Unit 2](https://docs.m5stack.com/en/unit/rfid2) | 1 | **optional** (NFC); only the board inside is used |
| 9 | Case | 1 | printed |
| 10 | Screw M2.5x8, countersunk, 90° head | 4 | 8 mm including the head; **never longer** |
| 11 | JavaCard with the Specter applet | 1 | [specter-javacard](https://github.com/cryptoadvance/specter-javacard) |

Also: thin double-sided tape for the battery, a long thin
screwdriver or hex key (the screw heads sit 16 mm deep), a USB-C data cable
and, if you want, a microSD card.

## Printed parts

All of them, and the optional sleeve, are in one file:
[`specter2-all-parts.3mf`](specter2-all-parts.3mf). Pick your own printer in the
slicer and open it.

0.2 mm layers, back of the case down. Leave the slicer's supports off: the
card slot has a built-in one. Pull it out by the foot outside the case, straight, and check that a card slides through before going on.

## Before assembly

**1. Remove the Wi-Fi module.** The contest asks for no Wi-Fi hardware. The
firmware already holds the ESP32-C6 in reset, but the module has to come off the
board. This needs hot air, and it is the only soldering in the build without NFC.

**2. Check the resistors on the hat.** The hat ships set up for a Raspberry Pi.
On this board that lands on the pins used to install the firmware.

| Resistors | For this board |
|---|---|
| R47 and R48 | **fitted** |
| R44 and R45 | **empty** |

![Hat set up for this board](../../pictures/esp32p4/smartcard-hat-v109-esp32p4.jpg)

To avoid soldering, get a hat already set up this way. Hats older than V1.0.9
need [two wires](../../../README.md#fitting-the-hat-for-the-esp32-p4). Leave J32
empty: a socket there is too tall for the case.

**3. Check the battery plug.** Compare + and − on the plug with the marks on the
board **before** plugging it in. Plugs with the wires swapped are common, and a
swapped one can destroy the board.

**4. Install the firmware** with the
[web flasher](https://sandman21vs.github.io/specter-diy/), through the port
marked **UART**. This wipes the board.

**5. Test everything on the table**, before the case: screen and touch, camera,
microSD, card and, if you use it, NFC.

## Wiring

The hat needs no wires, it plugs into the header:

| Signal | Board | Header pin (Raspberry Pi numbers) | Waveshare numbers |
|---|---|---|---|
| Board to hat | GPIO21 | 16 | 15 |
| Hat to board | GPIO28 | 15 | 16 |
| 5 V | 5V | 2, 4 | 1, 3 |
| Ground | GND | 6 | 5 |

The two makers number the same header differently. Trust the names printed on
the board.

The optional NFC board uses four wires:

| RFID Unit 2 | Board | Header pin (Raspberry Pi numbers) | Waveshare numbers |
|---|---|---|---|
| SDA (yellow) | GPIO7 | 3 | 4 |
| SCL (white) | GPIO8 | 5 | 6 |
| VCC (red) | **3V3, never 5 V** | 1 | 2 |
| GND (black) | GND | 9 | 10 |

All four are on the long pins of the hat, in the row closer to the middle of the
case. Normal plugs are too tall there, so the wires go to a low 2x5 socket that
sits on the first ten pins. Nothing is soldered to the hat, only to the socket.
**For a solder-free build, leave the NFC board out.**

### Making the NFC cable

![Socket and wires on the hat](images/nfc-fios.png)

1. Cut the cable of the RFID Unit 2 about 130 mm from its white plug and keep the
   end with that plug. Strip about 1 mm of each wire.
2. Turn the socket so that the metal legs point **away from the hat**.
3. Solder the wires to one row of legs, counting from the end that goes to pin 1:

   | Leg | 1 | 2 | 3 | 4 | 5 |
   |---|---|---|---|---|---|
   | Wire | red (3V3) | yellow (SDA) | white (SCL) | none | black (GND) |

4. Cut the legs of the other row flush. **Two of them carry 5 V.** Cover the
   soldered legs with thin insulating tape.
5. With a multimeter, check that no two neighbouring legs touch, and that red goes
   to 3V3 and not to 5 V.

Pin 1 is at the camera end of the header. The soldered row goes toward the middle
of the case. The socket also fits turned around, which puts 5 V on the wrong
wire, so check it twice.

## Assembly

### 1. NFC board (optional)

![NFC board going into the case](images/steps/1-nfc.png)

Open the RFID Unit 2 and take the board out. Press it into the two hooks inside
the back: flat side down, round hole over the pin, the solder pins of the red plug
in the pocket beside it. Press until it clicks. Plug in its cable.

### 2. Buttons

![Button strip and its holes](images/steps/2-buttons.png)

From the inside, press the three pegs of the strip into the three small holes of
the side wall. Each button must move freely. If a peg is loose, add a drop of
glue. The signs outside show which is which, starting next to the microSD:

| Sign | Button | What it does |
|---|---|---|
| round arrow | reset | restarts the board |
| arrow into a tray | boot | hold it while pressing reset, to install firmware by hand |
| power | power | short press: on; hold 2 seconds: off |

![Signs under the buttons](images/simbolos.png)

### 3. Chassis

![Chassis under the board](images/steps/3-chassis.png)

If the four small support discs are still in the screw holes, push them out. Lay the board on its glass on a soft cloth and put
the chassis on the four standoffs, with the camera lens in the ring. Press it down
until the standoffs sit in their round seats and the two arms hold the header
socket. It should now stay on when you turn the set over.

![Underside of the chassis with its four seats](images/chassi.png)

### 4. Battery

![Battery sliding in tilted](images/steps/4-battery.png)

Slide the battery in tilted, first the edge that goes under the rests of the card
reader, then lay it flat. **Do not force or bend it.** The wall next to the header socket is
open in the middle, to slide double-sided tape under it. Hold it with thin tape
and plug it in, with the cable clear of the standoffs and the header.

### 5. Hat

![Pin header between the board and the hat](images/steps/5-header.png)

Both boards have sockets, so the male header (5) joins them. Push its **short**
side into the display board, whose socket is only about 5 mm deep. The long side
goes into the hat. The plastic body must sit flat on the socket, with no gap.

![Hat above the battery](images/steps/5-hat.png)

Press the hat onto the header, straight, until the card reader sits on the three
rests of the chassis. Check that no pin is outside its hole.

With NFC, push the 2x5 socket onto the first ten long pins, flat on the hat. Lead
the wires beside the pins, in through the gaps after the socket and along between
the two rows of pins, to the USB end of the hat.

### 6. Into the case

![Everything going into the case](images/steps/6-close.png)

With NFC, plug the white plug into the NFC board first. Lay the wires in the
narrow channel along the wall, beside the screw post, and fold the spare length
next to the battery.

Turn the set over and lower it into the case, screen up, without pinching a wire.
The ramp in the side wall leads the hat to its place. It should go down by hand. If it stops, take it out and look for the cause.

Before the screws, power it on and try a card, the camera and the buttons.

### 7. Screws

![Four screws from the back](images/steps/7-screws.png)

Put in the four screws from the back, each a few turns, then tighten them little
by little in a cross pattern. Stop when they touch: they thread into the
standoffs of the display board.

### 8. Ready

![Finished case with a card](images/steps/8-ready.png)

The card goes into the slot on the side, below the buttons and the microSD.
Insert it before switching on: the wallet looks for it at start. An NFC card goes
against the mark on the back.

## Final check

- [ ] The glass sits evenly, 0.5 mm below the rim
- [ ] Touch works up to all four edges
- [ ] The camera picture has no dark corners, and a QR code is read
- [ ] The USB-C cable goes in fully and charges
- [ ] The microSD goes in and comes out
- [ ] All three buttons click and come back
- [ ] The card goes in, is found and comes out
- [ ] It runs from the battery with the cable unplugged, and still finds the card
- [ ] NFC reads a card on the back (if fitted)

## If something is wrong

| Problem | Look at |
|---|---|
| The case does not close | hat not fully down; pinched wire; hat and reader thicker than 5.2 mm; hat pins too long |
| The card gets stuck | leftover support in the slot |
| Card not found | R47 and R48 fitted, R44 and R45 empty; card inserted before switching on; hat pressed in fully |
| The firmware does not install | use the **UART** port; R44 and R45 must be empty |
| Dark corners in the camera | camera off centre; see the [README](README.md#to-check-on-real-parts) |
| NFC not found | 2x5 socket not on the first ten pins, or turned around; SDA and SCL swapped; no 3V3 |

To open it, take out the four screws and lift the set out by the display. Unplug
the battery before touching anything else.

## Good to know

- **Battery capacity.** The contest asks for at least 1,500 mAh. Cells of this
  size are usually sold with less, about 1,000 to 1,200 mAh, so check the real
  capacity before buying. A larger cell needs a change to the chassis.
- **Card.** Try which way it goes in before closing the case.
