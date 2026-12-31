# Specter 2 smartcard case

Case for the Waveshare ESP32-P4-WIFI6-Touch-LCD-4.3 with the Smartcard Hat, the
bare board of an M5Stack RFID Unit 2 and a 504050 battery. 72 x 119.6 x **31.7 mm**.

Printed, assembled and tested.

![Front](images/frente.png)
![Back](images/costas.png)
![Exploded view](images/explodida.png)
![Inside, with the NFC wires](images/nfc-fios.png)
![NFC board](images/nfc.png)
![Card reader cradle](images/suporte.png)
![Card channel, cut open](images/corte-cartao.png)
![USB-C opening](images/usb.png)
![Button strip](images/botoes.png)

## Parts

Everything is in one file, [`specter2-all-parts.3mf`](specter2-all-parts.3mf): all the parts,
already turned the right way up, with their colours, and no printer settings. Pick your own
printer in the slicer, then open the file. The parts take 150 x 170 mm and 125 mm of height.

| Object | Print | Notes |
|---|---|---|
| `Specter 2 case` | 1x, back down | the case, ghost, whites of the eyes, NFC mark and signature are separate parts, so each can have its own colour; print `SlotSupport` in the same colour as the case |
| `Chassis` | 1x | with its four small support discs |
| `Buttons` | 1x | |
| `Sleeve` | 1x, standing on its closed end | optional; delete it if you do not want it |

**Colours.** Filament 1 is black, 2 is red (buttons, ghost, NFC mark, signature) and 3 is white (eyes).
In OrcaSlicer 2.6, open the file as a project and the three filaments get these colours. If you
import only the geometry, or use another slicer, the parts may take the colours of your own
filaments, or come in one colour: then set them by hand. Without a multi-colour printer,
print everything with one filament.

The colours only change in the first 4 mm of the print. If you want the sleeve in another
colour, print it on a plate of its own, or the printer changes filament on every layer.
On a 180 x 180 mm bed there is no room for the prime tower: move the sleeve to a second plate.

**Settings.** I print with 0.2 mm layers, 2 walls and 15% infill in PLA. The sleeve stands
tall, so give it a 3 mm outer brim. OrcaSlicer estimates about 4.5 h on a Creality K1C or 9.5 h on
a Prusa MK3S for the whole plate, and about 125 g; half of that is the sleeve.

**Sleeve.** A slip-on cover for the screen. It slides on the rim and never touches
the glass. Pinch the case through the two side openings and pull it out. Take the smartcard
and the microSD out first if they stick out.

![Sleeve, half open](images/sleeve.png)

**Leave the slicer's supports off.** The roof of the card slot has its own support,
drawn in CAD: 11 thin ribs that climb into the slot from a foot beside the case and stop
two empty layers under the roof. Pull it out by the foot, straight.

The chassis and the button strip print flat side down, without slicer supports. The
chassis has four small discs (`SeatSupport0` to `3`) under its screw holes, so the
ledges there do not start in the air; push them out from the other side. All the built-in supports are separate parts: delete them in
the slicer if you prefer its own. The
case, chassis and buttons are also separate STEP files in [`step/`](step/).

Hardware: 4x M2.5x8 countersunk (90 degree head), 2x20 male header, 2.54 mm pitch, 11.55 mm long.

## Stack, from the glass back

| Depth (mm) | What |
|---|---|
| 0 | glass; the rim stands 0.5 mm above it |
| 11.18 | faces of the board's four standoffs |
| 10.2 - 12.4 | chassis; the standoffs go 1 mm into it, so their faces rest at 11.2 |
| 12.4 - 17.4 | battery, 40.8 x 52.6 mm tray |
| 12.35 - 23.39 | header body (2.54) and hat socket (8.5) |
| 23.4 - 28.4 | hat (1 mm board) and card reader |
| 24.4 - 29.5 | long pins of the hat's connector, up to 29.75; the pocket goes to 30.2 |
| 24.7 - 28.6 | 2x5 socket for the NFC wires on the first ten long pins |
| 28.6 | ribs of the back, 0.2 behind the card reader |
| 31.2 | back |

The screws clamp standoff, chassis and post, so they do not pull the board off
the display. Do not use screws longer than M2.5x8. The heads are
countersunk, so the hole ends in a 45 degree cone and prints without support.
With 8 mm (measured with the head), 3.8 mm of thread sits in the standoff and the
tip stops 0.25 mm short of the board. The heads sit 16 mm deep: use a long, thin key.

![Screw, cut open](images/corte-parafuso.png)

## Assembly

Parts list, wiring and illustrated steps: **[ASSEMBLY.md](ASSEMBLY.md)**.

[montagem.mp4](images/montagem.mp4) shows it coming apart and going together.
`assembly.sc` is the same as a motion study.

![Card reader between chassis and back](images/corte-leitor.png)

## To check on real parts

- **Camera.** It is glued to the back of the board, centred 44.75 mm from the
  middle of the glass, towards the camera end. The ring leaves 1.1 mm around the
  lens. The funnel keeps 30 degrees per side clear, 22 on the hat's side. Look at
  the live picture before closing: dark corners mean the camera sits off centre.
- The USB-C shell is 8.94 x 3.16 mm and its centre is 8.82 mm behind the glass.
  The wall around it is dished, so the port sits only 1.4 mm deep and
  just the metal tip goes through the 10 x 4.2 mm hole. Plug bodies up to
  14 x 8.6 mm fit the seat in front of it (USB-C spec: 12.35 x 6.5 mm).
- The dish around the buttons and the microSD leaves a 1.5 mm wall.
- The button pegs are 2.84 mm over their corners. The first version had 3.2 mm and
  did not go in; these do.
- **Card channel.** 2.25 mm high and 54.8 mm wide, from the slot to the reader: the
  case carries the floor and sides, the chassis the roof. The card's
  near face sits 1.8 mm off the hat's board (2.8 mm measured on my hat, 1 mm board
  included); if yours differs, change `CARD`, `CD0` and `CD1` in `case.ts`. How far the
  card goes in comes from an outline, not from a datasheet, so try a card before closing.
- **Card reader height.** Board and reader together measure 5 mm on my hat (1 + 4)
  and the ribs leave 0.2 mm. If yours is over 5.2 mm the case will not close:
  change `READER` in `case.ts`. The cradle leaves 0.3 mm around the hat.
- **Long pins of the hat.** 14.6 mm from the connector's face to the tips, at most
  15.3 mm. The back is 1 mm thick behind them. Longer pins must be cut.
- **Chassis.** Four round seats (5.6 mm) take the standoffs, 5.5 mm in Waveshare's
  STEP file, and two small arms squeeze the ends of the board's header socket by
  0.12 mm each. That should hold the chassis while the set is turned over. If it
  is too loose or too tight, change `GRIP` and `SEATD` in `case.ts`. The seats
  cannot be deeper: there are parts of the board right under the chassis.
- **NFC socket and wires.** The socket is drawn from the seller's drawing, the
  wires as 1.1 mm. Check that the long pins go right through the socket.
- J32 on the hat must be left empty: a socket there is too tall.
- The hooks of the NFC board (0.3 mm of grip per side) are copied from my
  [earlier case](https://www.printables.com/model/1828647-waveshare-esp32-p4-43-hardware-wallet-case-kern-sp);
  press until it clicks. A 0.8 mm deep pocket leaves room for the solder pins under
  the red plug, which stick out 0.55 mm;
  the reader's cable has 8 mm between connector and wall.
- A PN532 V3 does not fit next to the hat (about 40 x 43 mm in a 26 mm bay).

## Sources

| File | What it is |
|---|---|
| `specter2-smartcard-case.sc` | the design, in SolidCraft; `case.ts` is the script that builds it (`run_script`), all sizes at the top |
| `assembly.sc` | the same with the motion study of the assembly |
| `sleeve.sc`, `sleeve.ts` | the sleeve; `sleeve-fit.sc` shows it on the case |
| `specter2-smartcard-case.step`, `sleeve.step` | the printable parts together |
| `step/case.step`, `chassis.step`, `buttons.step` | the printed parts one by one |
| `step/display-board.step` | the display board: simple blocks with the sizes that matter for a case, plus the real USB-C connectors |
| `step/nfc-rfid-unit-2.step` | the bare board of the M5Stack RFID Unit 2 with its plug, simplified |
| `step/battery-504050.step` | the battery, as a block |
| `step/header-2x20.step` | the pin header between board and hat |
| `step/smartcard-hat-v1.0.8.step` | the Smartcard Hat, complete |

All of them except the hat keep their place in the assembled wallet, so they line up when
opened together.

### Models by others

- **Smartcard Hat:** exported from CryptoGuide's
  [KiCad files](https://github.com/3rdIteration/seedsigner/tree/dev/electronics/SmartcardHat), v1.0.8 (MIT).
- **USB-C connectors** (in `step/display-board.step`, `specter2-smartcard-case.sc` and `assembly.sc`):
  from Waveshare's 3D model of the board. They belong to Waveshare and are not
  covered by the licence of this repository. The complete model is
  [on their site](https://files.waveshare.com/wiki/ESP32-P4-WIFI6-Touch-LCD-4.3/ESP32-P4-WIFI6-Touch-LCD-4.3.zip).
