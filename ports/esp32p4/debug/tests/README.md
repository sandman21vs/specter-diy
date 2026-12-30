# Tests on a real board

`boardtest.py` shows QR codes on the computer screen, lets the camera of the
board read them, and uses the debug server to compare the result.

> [!CAUTION]
> Use a board without real funds. The build with the debug server is insecure on
> purpose, see [the guide of the debug server](../README.md).

## 1. What you need

- The board, with a [build that has the debug server](../README.md#1-build-and-flash).
- The USB cable in the **UART** connector of the board.
- A PIN on the board, set by hand once. The tests use `0000`, or `--pin 1234`.
- Python 3 on the computer, with these packages:

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r ports/esp32p4/debug/tests/requirements.txt
```

Run everything from the top folder of the repository.

## 2. Place the board

1. Start `python ports/esp32p4/debug/tests/boardtest.py place` and open
   <http://127.0.0.1:8792/> in a browser. The page is only visible on your
   computer. Leave it open for all tests, and do not let the screen turn off.
2. Put the board in front of the code, with the camera facing the screen.
3. Run `place` again and look at `camera.png`. The code must be whole and sharp.

If it is not:

| Problem | Option |
|---|---|
| The code is washed out | `--dim 0.3` (1 is white, the default is 0.4) |
| The code is too small or too large | `--width 700` (pixels) |
| The code is out of the picture | `--x 50 --y 70` (its center, in % of the page) |

Use the same options in the other tests.

## 3. Run a test

```sh
python ports/esp32p4/debug/tests/boardtest.py read
```

| Test | What it checks | Time |
|---|---|---|
| `read` | text, SeedQR, PSBT in one code, animated and as UR; the content is compared with what was shown | 1 min |
| `hostile` | wrong part numbers, too many parts, broken UR, random bytes: the board must refuse them and come back to the menu | 1 min |
| `memory` | scans different codes for `--seconds 60` and compares the free memory | 1 min |
| `sign` | signs a PSBT on the board, reads the signed one from the screen and checks the signature on the computer | 1 min |
| `card` | unlocks the board with a smartcard, loads its key and locks the board, `--cycles 3` times | 1 min |

The command ends with an error when a check fails. `read --inverted` shows light
codes on a dark background, for boards that can read them. A dense code depends a lot on
the light and the distance, so repeat the test before you call it a bug.

The serial port is found by itself. With more than one device, use `--port`.

## 4. What the tests change

| | |
|---|---|
| Key | If no key is loaded, a public test recovery phrase is scanned. It stays in memory until the board restarts. |
| Network | `sign` changes to regtest, and back at the end. |
| Wallets and settings | Not changed. The app folder of the test key may be created. |
| SD card | Not used. |
| Smartcard | Nothing is written. The PIN is entered once per cycle and never tried again when it is refused, but a wrong `--pin` still costs one attempt. |

After a stopped test, restart the board: until then the scanner may still keep
the codes for the test instead of handing them to the wallet. Restart it after `card`
too: the other tests stop when a key other than the test one is loaded.

## 5. Test data

`data.json` has a public recovery phrase and a PSBT for it, also as UR parts. Both
are already public in the test suite of this repository. Never send funds to that key.
