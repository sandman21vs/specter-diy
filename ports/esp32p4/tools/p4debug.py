#!/usr/bin/env python3
"""See and control a board that runs a build with CONFIG_SPECTER_USB_DEBUG.

    p4debug.py info                  what is running
    p4debug.py shot screen.png       screenshot
    p4debug.py tree                  texts and widgets on the screen, as JSON
    p4debug.py tap 240 400           touch a point...
    p4debug.py tap "Settings"        ...or the widget with this text
    p4debug.py hold 240 400 1500     long press, in ms
    p4debug.py swipe 400 400 80 400  drag from one point to another
    p4debug.py key 1 2 3 4           keys of the keyboard on the screen
    p4debug.py run "lv.screen_active()"   Python on the board
    p4debug.py perf tap "Settings"   how long each frame took during a command
    p4debug.py wait 500              pause, in ms
    p4debug.py log 10                print the log for 10 seconds
    p4debug.py reboot

Several commands in one go, separated by a comma argument:
    p4debug.py tap "Settings" , wait 500 , shot settings.png

Needs pyserial (the Python environment of the ESP-IDF has it). Also usable as
a module: `with Board() as b: b.tap("Settings"); b.shot("x.png")`.

Only for keys without real funds: this shows recovery phrases on a computer.
"""
import argparse
import json
import struct
import sys
import time
import zlib

import serial
import serial.tools.list_ports

STX = b"\x02"
MAGIC = STX + b"P4D"
SLOW, FAST = 115200, 921600


class DebugError(Exception):
    pass


def find_port():
    for p in serial.tools.list_ports.comports():
        if p.vid == 0x1A86:
            return p.device
    raise DebugError("no board found: plug the UART connector, or pass --port")


def write_png(path, width, height, rgb565):
    rows = bytearray()
    for y in range(height):
        rows.append(0)
        for (v,) in struct.iter_unpack("<H", rgb565[y * width * 2:(y + 1) * width * 2]):
            r, g, b = v >> 11, (v >> 5) & 63, v & 31
            rows += bytes((r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data)))

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes(rows)))
                + chunk(b"IEND", b""))


class Board:
    def __init__(self, port=None, fast=True, log=None):
        self.log = log
        self.buffer = b""
        self.serial = serial.Serial(port or find_port(), SLOW, timeout=0.05)
        # Closing the port must not toggle the reset line of the board
        try:
            import termios

            attrs = termios.tcgetattr(self.serial.fd)
            attrs[2] &= ~termios.HUPCL
            termios.tcsetattr(self.serial.fd, termios.TCSANOW, attrs)
        except ImportError:
            pass
        self._connect()
        if fast:
            self.request("baud", baud=FAST)
            self.serial.baudrate = FAST
            time.sleep(0.05)
            self.request("ping", timeout=3)

    def _connect(self):
        # a previous run may have left the fast speed on, the board drops it
        # after some seconds without requests
        end = time.time() + 40
        while time.time() < end:
            for baud in (SLOW, FAST):
                self.serial.baudrate = baud
                try:
                    self.request("ping", timeout=1.0)
                    return
                except DebugError:
                    pass
        raise DebugError(
            "no answer. Is this a build with CONFIG_SPECTER_USB_DEBUG=y?")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        try:
            if self.serial.baudrate != SLOW:
                self.request("baud", baud=SLOW)
        except (DebugError, serial.SerialException):
            pass
        self.serial.close()

    def _logged(self, data):
        if self.log and data:
            self.log(data.decode("utf-8", "replace"))

    def _frame(self, timeout):
        end = time.time() + timeout
        while time.time() < end:
            at = self.buffer.find(MAGIC)
            if at < 0:
                keep = max(0, len(self.buffer) - len(MAGIC) + 1)
                self._logged(self.buffer[:keep])
                self.buffer = self.buffer[keep:]
            else:
                self._logged(self.buffer[:at])
                self.buffer = self.buffer[at:]
                if len(self.buffer) >= 13:
                    size, crc = struct.unpack("<II", self.buffer[5:13])
                    if size > 2_000_000:
                        self.buffer = self.buffer[4:]
                        continue
                    if len(self.buffer) >= 13 + size:
                        kind = self.buffer[4:5]
                        payload = self.buffer[13:13 + size]
                        self.buffer = self.buffer[13 + size:]
                        if zlib.crc32(payload) != crc:
                            raise DebugError("damaged answer, try again")
                        return kind, payload
            data = self.serial.read(max(1, self.serial.in_waiting))
            if data:
                self.buffer += data
                # large answers take a while
                end = max(end, time.time() + 1)
        raise DebugError("no answer from the board")

    def request(self, op, timeout=15, **args):
        line = json.dumps(dict(args, op=op), separators=(",", ":")).encode()
        if len(line) > 250:
            raise DebugError("request too long")
        self.buffer = b""
        self.serial.write(STX + line + b"\n")
        kind, payload = self._frame(timeout)
        if kind == b"S":
            return payload
        res = json.loads(payload)
        if "error" in res:
            raise DebugError(res["error"])
        return res["ok"]

    def info(self):
        return self.request("info")

    def shot(self, path=None):
        for attempt in range(3):
            try:
                data = self.request("shot", timeout=20)
                break
            except DebugError:
                if attempt == 2:
                    raise
        width, height = struct.unpack("<HH", data[:4])
        pixels = zlib.decompress(data[4:])
        if path:
            write_png(path, width, height, pixels)
        return width, height, pixels

    def tree(self):
        names = ("layer", "depth", "type", "text", "x1", "y1", "x2", "y2", "clickable")
        return [dict(zip(names, row)) for row in self.request("tree")]

    def find(self, text):
        """Center of the frontmost text that is equal to, or contains, text"""
        items = [i for i in self.tree() if isinstance(i["text"], str) and i["text"].strip()]
        for match in (lambda t: t == text, lambda t: text.lower() in t.lower()):
            for i in items:
                x, y = (i["x1"] + i["x2"]) // 2, (i["y1"] + i["y2"]) // 2
                if match(i["text"]) and 0 <= x < 480 and 0 <= y < 800:
                    return x, y
        raise DebugError("no %r on the screen. There is: %s" % (
            text, ", ".join(repr(i["text"]) for i in items)))

    def touch(self, seq):
        """seq: [ms to wait before, x, y, pressed] for each step"""
        for start in range(0, len(seq), 8):
            self.request("touch", seq=seq[start:start + 8])
            while self.request("touching"):
                time.sleep(0.01)

    def tap(self, x, y=None, hold=80):
        if y is None:
            x, y = self.find(x)
        self.touch([[0, x, y, 1], [hold, x, y, 0]])

    def swipe(self, x1, y1, x2, y2, ms=250):
        n = 7
        steps = [[ms // n if i else 0, x1 + (x2 - x1) * i // (n - 1),
                  y1 + (y2 - y1) * i // (n - 1), 1] for i in range(n)]
        self.touch(steps + [[30, x2, y2, 0]])

    def key(self, *keys):
        for k in keys:
            self.request("key", key=k)

    def run(self, code):
        size = 60
        for i in range(0, len(code), size):
            self.request("code", part=code[i:i + size], first=i == 0)
        return self.request("run", timeout=60)

    def wait_text(self, text, timeout=20):
        end = time.time() + timeout
        while True:
            try:
                return self.find(text)
            except DebugError:
                if time.time() > end:
                    raise
                time.sleep(0.2)

    def perf(self, action, settle=1.0):
        """[start in ms, duration in ms] of each frame drawn during action()"""
        self.request("perf", on=1)
        action()
        time.sleep(settle)
        return [(start, us / 1000) for start, us in self.request("perf", on=0)]

    def read_log(self, seconds):
        end = time.time() + seconds
        while time.time() < end:
            self._logged(self.serial.read(max(1, self.serial.in_waiting)))
            # keeps the fast speed alive
            if self.serial.baudrate != SLOW and int(time.time()) % 5 == 0:
                self.request("ping")


def command(board, args):
    name, args = args[0], args[1:]
    numbers = [int(a) for a in args if a.lstrip("-").isdigit()]
    if name == "info":
        print(json.dumps(board.info(), indent=2))
    elif name == "shot":
        board.shot(args[0])
    elif name == "tree":
        for i in board.tree():
            print(json.dumps(i, ensure_ascii=False))
    elif name == "tap":
        board.tap(*numbers) if len(args) == 2 and len(numbers) == 2 else board.tap(args[0])
    elif name == "hold":
        board.tap(numbers[0], numbers[1], hold=numbers[2] if len(numbers) > 2 else 1000)
    elif name == "swipe":
        board.swipe(*numbers[:4])
    elif name == "key":
        board.key(*args)
    elif name == "run":
        print(board.run(args[0]))
    elif name == "perf":
        frames = board.perf(lambda: command(board, args))
        for start, ms in frames:
            print("%6d ms  %6.1f ms" % (start - frames[0][0], ms))
        print("%d frames" % len(frames))
    elif name == "wait":
        time.sleep(numbers[0] / 1000)
    elif name == "log":
        board.log = lambda text: (sys.stdout.write(text), sys.stdout.flush())
        board.read_log(numbers[0] if numbers else 10)
    elif name == "reboot":
        board.request("reboot")
        board.serial.baudrate = SLOW
    else:
        raise DebugError("unknown command: %s, see --help" % name)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port")
    parser.add_argument("--slow", action="store_true", help="stay at 115200 baud")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    options = parser.parse_args()
    commands = [[]]
    for arg in options.command:
        if arg == ",":
            commands.append([])
        else:
            commands[-1].append(arg)
    if not commands[0]:
        parser.error("no command, see --help")
    try:
        with Board(options.port, fast=not options.slow) as board:
            for c in commands:
                command(board, c)
    except (DebugError, serial.SerialException) as e:
        sys.exit("error: %s" % e)


if __name__ == "__main__":
    main()
