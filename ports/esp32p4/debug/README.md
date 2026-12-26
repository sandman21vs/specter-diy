# Testing on the board over USB

The branch `esp32p4-usb-debug` is the main branch, `esp32-p4-port`, plus a debug
server. A computer, a script or an AI assistant can use the board through the
cable like a person would: see the screen, tap, type, and read texts and errors.

> [!CAUTION]
> **Insecure on purpose.** Anyone with the cable can see the recovery phrase,
> tap the screen and run Python on the board. Use test keys only, never a
> recovery phrase that holds real funds. While this firmware is on the board, a
> red "USB DEBUG - NOT SECURE" label stays at the bottom of the screen.

This branch is never merged into `esp32-p4-port` and never used for a release.

## 1. Build and flash

You need the build environment from the [main README](../../../README.md)
(`ports/esp32p4/tools/setup.sh`, once). Run everything from the top folder of
the repository, with the cable in the **UART** connector of the board.

```sh
git fetch origin
git switch esp32p4-usb-debug
git submodule update --init

# once per computer: the debug server is off until you ask for it
echo CONFIG_SPECTER_USB_DEBUG=y > ports/esp32p4/boards/WAVESHARE_P4_43/sdkconfig.local

ports/esp32p4/tools/build.sh
ports/esp32p4/tools/build.sh flash
```

For a board with chip v3.x, put `P4_REV3=1` before both `build.sh` commands.
To find out which one you have:

```sh
. ports/esp32p4/tools/env.sh
python -m esptool --chip esp32p4 flash_id
```

Flashing keeps the PIN, the wallets and the settings of the board.

## 2. Try it

```sh
. ports/esp32p4/tools/env.sh
python ports/esp32p4/tools/p4debug.py info
python ports/esp32p4/tools/p4debug.py shot screen.png
```

| Command | What it does |
|---|---|
| `shot screen.png` | saves a picture of the screen |
| `tree` | lists the texts and buttons, with their positions |
| `tap "Settings"` | taps the text, whole or in part |
| `tap 240 400` | taps a point; the screen is 480 x 800 |
| `key 0 0 0 0` | presses keys of the keyboard on the screen, e.g. the PIN |
| `swipe 400 400 80 400` | drags from one point to another |
| `hold 240 400 1500` | long press, in ms |
| `run "lv.screen_active()"` | runs Python on the board |
| `perf tap "Settings"` | shows how long each frame took |
| `log 10` | prints the log for 10 seconds |
| `reboot` | restarts the board |

Put several commands in one line with a comma between spaces:

```sh
python ports/esp32p4/tools/p4debug.py key 0 0 0 0 , tap "Next" , wait 2000 , shot menu.png
```

Only one program can use the cable at a time. "No answer" or "multiple access on
port" usually means that another one is still running.

## 3. Test scripts

`p4debug.py` is also a Python module. This one enters the PIN `0000`, puts a file
on the SD card and looks at the internal state:

```python
import sys
sys.path.insert(0, "ports/esp32p4/tools")
from p4debug import Board

with Board() as b:
    b.wait_text("PIN")
    b.key("0", "0", "0", "0")
    b.tap("Next")
    b.wait_text("What do you want to do?")

    b.run("import platform as P; P.sdcard.mount()")
    b.run("f = open('/sd/test.txt', 'wb'); f.write(b'hello'); f.close()")
    b.run("P.sdcard.unmount()")

    # the running app: hosts, apps, keystore...
    b.run("from hosts import Host; S = Host.parent")
    print(b.run("[(type(h).__name__, h.enabled) for h in S.hosts]"))
    b.shot("menu.png")
```

**QR codes.** Show the code on the computer screen, point the camera of the board
at it and take a `shot`: the picture includes the camera preview. If the code is
washed out, lower the brightness or show it in grey instead of white.

**What this does not test:** the touch of a finger on the glass, the brightness
and colors of the panel, and the cards. `key` skips the touch.

## 4. Test another branch

Join it with this one in a branch that you throw away afterwards:

```sh
git switch -c test/my-feature my-feature
git merge esp32p4-usb-debug
git submodule update --init
```

Build and flash as in step 1. Commit fixes on `my-feature`, not here, so that the
debug server never gets into a pull request.

## 5. Keep this branch up to date

Do this whenever `esp32-p4-port` gets new commits. Always merge in this
direction, from the main branch into this one:

```sh
git fetch origin
git switch esp32p4-usb-debug
git pull --ff-only
git merge origin/esp32-p4-port
git submodule update --init
```

If there are conflicts, they are most likely in `tools/build.sh`. Keep what the
main branch changed, and also the parts of this branch: `P4_RELEASE`,
`usb_debug_on` and the `-debug` build folder.

Check it on a board before you push:

```sh
ports/esp32p4/tools/build.sh
ports/esp32p4/tools/build.sh flash
. ports/esp32p4/tools/env.sh
python ports/esp32p4/tools/p4debug.py info , shot screen.png
git push origin esp32p4-usb-debug
```

To see everything that this branch adds to the main one:

```sh
git diff origin/esp32-p4-port...esp32p4-usb-debug
```

## 6. Back to the normal firmware

Turn the option off, or the next build has the server again:

```sh
rm ports/esp32p4/boards/WAVESHARE_P4_43/sdkconfig.local
git switch esp32-p4-port
git submodule update --init
ports/esp32p4/tools/build.sh
ports/esp32p4/tools/build.sh flash
```

The red label is gone when the normal firmware is running. You can also use the
[web flasher](https://sandman21vs.github.io/specter-diy/), but that one erases
the storage of the board.

## Safeguards

- The debug server is off by default, also on this branch.
- `build.sh package` always builds without it, and refuses an image that has it.
- `publish-flasher.sh` refuses such an image too.
