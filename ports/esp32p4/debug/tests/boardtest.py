#!/usr/bin/env python3
"""Tests on a real board, with QR codes shown on the computer screen.

    boardtest.py place      show a code and save what the camera sees
    boardtest.py read       text, SeedQR and PSBT codes, compared byte by byte
    boardtest.py hostile    broken codes: the board must refuse them and go on
    boardtest.py memory     scan again and again and watch the free memory
    boardtest.py sign       sign a PSBT and check the signature here
    boardtest.py card       unlock with a smartcard and load its key

Needs a build with CONFIG_SPECTER_USB_DEBUG=y. See README.md in this folder.

Use only a board without real funds.
"""
import argparse
import base64
import hashlib
import http.server
import io
import json
import random
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from p4debug import Board, DebugError, FAST, SLOW  # noqa: E402

DATA = json.loads((HERE / "data.json").read_text())
PSBT = DATA["psbt"].encode()
MENU = "Lock device"        # only in the main menu with a key loaded
NO_KEY = "What do you want to do?"


class Failed(Exception):
    """the test cannot go on"""


class Page:
    """The web page with the QR code, served on this computer only."""

    def __init__(self, port, place):
        self.place = place
        self.images = {}
        self.state = {}
        self.id = int(time.time() * 1000)
        self.seen = threading.Event()
        self.show([])
        page = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                name = self.path.split("?")[0].lstrip("/")
                if name == "":
                    kind, body = "text/html", (HERE / "page.html").read_bytes()
                elif name == "state.json":
                    page.seen.set()
                    kind, body = "application/json", json.dumps(page.state).encode()
                elif name in page.images:
                    kind, body = "image/png", page.images[name]
                else:
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = "http://127.0.0.1:%d/" % port

    def wait_open(self):
        if not self.seen.wait(2):
            print("Open %s in a browser, in front of the camera." % self.url, flush=True)
            if not self.seen.wait(120):
                raise Failed("nobody opened the page")
            time.sleep(1)

    def show(self, parts, inverted=False, ms=250):
        """shows one code, or several in turn; parts are str or bytes"""
        self.id += 1
        images = {}
        for i, part in enumerate(parts):
            import segno

            out = io.BytesIO()
            colours = {"dark": "white", "light": "black"} if inverted else {}
            segno.make(part, error="l", micro=False, boost_error=False).save(
                out, kind="png", scale=6, border=4, **colours)
            images["%d_%d.png" % (self.id, i)] = out.getvalue()
        self.images = images
        self.state = dict(self.place, id=self.id, ms=ms, images=list(images))

    def blank(self):
        self.show([])


class Tester:
    def __init__(self, options):
        self.pin = options.pin
        self.page = None
        self.failures = 0
        self.board = Board(options.port)

    # --- the screen of the board

    def texts(self):
        return [i["text"] for i in self.board.tree()
                if isinstance(i["text"], str) and i["text"].strip()]

    def tap(self, text, pause=0.7):
        self.board.tap(text)
        time.sleep(pause)

    def run(self, code):
        return self.board.run(code)

    def shot(self, path):
        self.board.shot(str(path))
        try:
            self.board.request("ping", timeout=1)
        except DebugError:
            # a long screenshot can drop the board back to the slow speed
            link = self.board.serial
            link.baudrate = SLOW
            self.board.buffer = b""
            time.sleep(0.2)
            link.reset_input_buffer()
            self.board._connect()
            self.board.request("baud", baud=FAST)
            link.baudrate = FAST
            time.sleep(0.05)
            self.board.request("ping", timeout=3)

    def result(self, name, ok, note=""):
        self.failures += not ok
        print("%-6s %-30s %s" % ("ok" if ok else "FAILED", name, note), flush=True)

    # --- getting to the menu

    def unlock(self, timeout=60):
        """enters the PIN once; never twice, a wrong one costs an attempt"""
        entered = False
        end = time.time() + timeout
        while time.time() < end:
            texts = self.texts()
            joined = " ".join(texts)
            if "I understand" in texts:
                self.tap("I understand", 1.5)
            elif "attempts left" in joined:
                raise Failed("the board refused the PIN, check --pin")
            elif MENU in texts or NO_KEY in texts:
                return texts
            elif "PIN" in joined and "Next" in joined:
                if entered or "Choose" in joined or "Confirm your PIN" in joined:
                    raise Failed("the board asks for a new PIN: set it by hand first")
                entered = True
                self.board.key(*self.pin)
                time.sleep(0.3)
                self.tap("Next", 1.5)
            else:
                time.sleep(0.4)
        raise Failed("no menu on the screen, it shows: %s" % self.texts()[:6])

    def prepare(self):
        """main menu with the test key, which is only kept in memory"""
        texts = self.unlock()
        self.run("from hosts import Host; S = Host.parent")
        if MENU not in texts:
            self.tap("Import recovery phrase")
            self.page.show([DATA["mnemonic"]])
            time.sleep(0.4)
            self.tap(next(t for t in self.texts() if "QR" in t), 0)
            self.board.wait_text("Imported", 25)
            self.page.blank()
            self.tap("Confirm", 1)
            self.board.wait_text(MENU, 20)
        if not any(DATA["fingerprint"] in t for t in self.texts()):
            raise Failed("another key is loaded: restart the board first")

    def home(self):
        for _ in range(6):
            texts = self.texts()
            if MENU in texts:
                return
            for button in ("OK", "Cancel", "Close", "Continue"):
                # some buttons have an icon in front of the text
                found = [x for x in texts if x == button or x.endswith(" " + button)]
                if found:
                    try:
                        self.tap(found[0])
                    except DebugError:
                        pass    # the screen has just changed
                    break
            else:
                time.sleep(0.5)
        raise Failed("cannot get back to the menu: %s" % self.texts()[:6])

    # --- scanning

    def capture(self):
        """keeps what the scanner reads instead of handing it to the apps"""
        self.run("import hashlib")
        self.run(
            "async def _keep(stream, popup=True, appname=None, show_fn=None):\n"
            "    stream.seek(0)\n"
            "    d = stream.read()\n"
            "    d = d.encode() if isinstance(d, str) else d\n"
            "    S.read_ = (len(d), hashlib.sha256(d).digest())\n"
            "S.process_host_request = _keep")

    def release(self):
        self.run("del S.process_host_request")

    def scan(self, parts, limit=15, **how):
        """-> (what was read or None, message on the screen, seconds)"""
        self.run("S.read_ = None")
        self.page.show(parts, **how)
        time.sleep(0.35)
        self.tap("Scan QR code", 0)
        start = time.time()
        read, message = None, ""
        while time.time() - start < limit:
            self.run("X = S.read_")
            read = self.run("X")
            read = eval(read) if isinstance(read, str) else read
            if read:
                break
            texts = self.texts()
            if MENU not in texts and not any("Scanning" in t for t in texts):
                message = " / ".join(texts[2:5]).replace("\n", " ")[:90]
                break
            time.sleep(0.08)
        seconds = time.time() - start
        self.page.blank()
        if read:
            # the scan screen closes by itself: a tap on its Cancel button now
            # could land on what the menu has in the same place
            end = time.time() + 5
            while MENU not in self.texts() and time.time() < end:
                time.sleep(0.1)
        self.home()
        return read, message, seconds

    def memory(self):
        """-> free bytes: Python heap, internal RAM, PSRAM"""
        self.run("import gc, esp32; gc.collect()")
        self.run("X = (gc.mem_free(), sum(h[1] for h in esp32.idf_heap_info(0x804)),"
                 " sum(h[1] for h in esp32.idf_heap_info(0x400)))")
        free = self.run("X")
        return eval(free) if isinstance(free, str) else tuple(free)


def animated(data, count):
    """base64 PSBT as pMofN parts"""
    text = data.decode()
    size = -(-len(text) // count)
    return ["p%dof%d %s" % (i + 1, count, text[i * size:(i + 1) * size])
            for i in range(count)]


def test_place(t, options):
    # half of an animated code, so the board keeps scanning
    t.page.show(["p1of2 Specter board test"])
    t.tap("Scan QR code", 2)
    path = options.out / "camera.png"
    t.shot(path)
    t.home()
    print("Saved %s: the code must be whole and sharp in it." % path)


def test_read(t, options):
    raw = base64.b64decode(PSBT)
    zeros = bytes([0, 1, 2, 0, 255, 10, 13, 26] * 2)
    high = bytes(range(255, 223, -1))
    cases = [
        ("text", ["bitcoin:test"], b"bitcoin:test"),
        ("SeedQR", ["0011" * 12], b"0011" * 12),
        ("compact SeedQR, 12 words", [zeros], zeros),
        ("compact SeedQR, 24 words", [high], high),
        ("PSBT, animated, 2 parts", animated(PSBT, 2), PSBT),
        ("PSBT, animated, 5 parts", animated(PSBT, 5), PSBT),
        ("PSBT, UR, 3 parts", DATA["ur300"], raw),
        ("PSBT, UR, 7 parts", DATA["ur120"], raw),
        ("PSBT in one dense code", [PSBT.decode()], PSBT),
    ]
    t.capture()
    for name, parts, want in cases:
        for _ in range(2):      # a dense code can need a second scan
            read, message, seconds = t.scan(parts, inverted=options.inverted)
            if read:
                break
        same = bool(read) and read[1] == hashlib.sha256(want).digest()
        t.result(name, same, "%.1f s" % seconds if same else
                 "read something else" if read else message or "not read")
    t.release()


def test_hostile(t, options):
    ur = DATA["ur120"][0]
    noise = random.Random(3)
    cases = [
        ("part 9 of 3", ["p1of3 aaaa", "p9of3 bbbb"]),
        ("part 0", ["p0of3 aaaa", "p1of3 bbbb"]),
        ("300 parts", ["p1of300 aaaa", "p2of300 bbbb"]),
        ("totals that differ", ["p1of3 aaaa", "p1of2 bbbb"]),
        ("a part and a plain code", ["p1of3 aaaa", "no prefix"]),
        ("UR with changed data", [ur[:-6] + "AAAAAA"]),
        ("UR with a huge part count",
         ["UR:CRYPTO-PSBT/1-4294967295/" + ur.split("/")[2]]),
        ("UR without data", ["UR:CRYPTO-PSBT/"]),
        ("broken UR:BYTES", ["UR:BYTES/9OF2/ABC/DEF", "UR:BYTES/XOFY/A/B"]),
    ]
    t.capture()
    for name, parts in cases:
        read, message, _ = t.scan(parts, limit=4)
        # a code without a valid prefix is plain text when it is seen first
        alone = [hashlib.sha256(p.encode()).digest() for p in parts]
        plain = bool(read) and read[1] in alone
        t.result(name, not read or plain,
                 "read as plain text" if plain else "it was accepted" if read else
                 message[:50] or "not accepted")
    # any bytes are a valid code: only the way back to the menu counts here
    for name, data in (("random bytes", bytes(noise.randrange(256) for _ in range(200))),
                       ("only zeros", bytes(100))):
        t.scan([data], limit=4)
        t.result(name, True, "back in the menu")
    t.release()


def test_memory(t, options):
    t.capture()
    t.scan(["warm up"])         # the first scan allocates what stays
    first = t.memory()
    print("%4s  %12s %12s %12s" % ("scan", "Python", "internal", "PSRAM"))
    print("%4d  %12d %12d %12d" % ((0,) + first))
    end = time.time() + options.seconds
    count = missed = 0
    while time.time() < end:
        text = "scan %d " % count * 6
        read, _, _ = t.scan([text], limit=8)
        missed += not read or read[1] != hashlib.sha256(text.encode()).digest()
        count += 1
        if count % 5 == 0:
            print("%4d  %12d %12d %12d" % ((count,) + t.memory()), flush=True)
    last = t.memory()
    t.release()
    t.result("all codes read", not missed, "%d scans, %d missed" % (count, missed))
    for name, a, b, slack in zip(("Python heap", "internal RAM", "PSRAM"),
                                 first, last, (20000, 2000, 20000)):
        t.result(name, a - b < slack, "%+d bytes" % (b - a))


def read_shot(path):
    import zxingcpp
    from PIL import Image

    return [c.text for c in zxingcpp.read_barcodes(Image.open(path))]


def test_sign(t, options):
    from embit import ec
    from embit.psbt import PSBT as Transaction

    network = t.run("S.network")
    network = network.strip("'\"")
    t.run("S.set_network('regtest')")
    try:
        t.page.show(animated(PSBT, 2))
        time.sleep(0.4)
        t.tap("Scan QR code", 0)
        t.board.wait_text("Confirm", 40)
        t.page.blank()
        for _ in range(4):
            if not any("Confirm" in x for x in t.texts()):
                break
            t.tap("Confirm", 3)
        parts, total, signed = {}, None, None
        end = time.time() + 60
        with tempfile.TemporaryDirectory() as folder:
            while signed is None and time.time() < end:
                path = Path(folder) / "screen.png"
                t.shot(path)
                for text in read_shot(path):
                    head, _, body = text.partition(" ")
                    if body and head.startswith("p") and "of" in head:
                        number, total = head[1:].split("of")
                        parts[int(number)] = body
                        if len(parts) == int(total):
                            signed = "".join(parts[i] for i in sorted(parts))
                    else:
                        signed = text
        if signed is None:
            t.result("signed PSBT on the screen", False,
                     "read %d of %s parts" % (len(parts), total))
            return
        before = Transaction.from_string(PSBT.decode())
        after = Transaction.from_string(signed)
        t.result("same transaction", before.tx.serialize() == after.tx.serialize())
        checks = [key.verify(ec.Signature.parse(sig[:-1]), before.sighash(i))
                  for i, inp in enumerate(after.inputs)
                  for key, sig in inp.partial_sigs.items()]
        t.result("signature is valid", bool(checks) and all(checks),
                 "%d signature(s)" % len(checks))
    finally:
        t.page.blank()
        t.home()
        t.run("S.set_network('%s')" % network)


def test_card(t, options):
    t.unlock()
    t.run("from hosts import Host; K = Host.parent.keystore")
    if t.run("hasattr(K, 'applet')") != "True":
        raise Failed("the board started without a smartcard: put it in and restart")
    for i in range(options.cycles):
        if MENU in t.texts():
            t.tap(MENU, 1.2)
            start = time.time()
            t.unlock()
            t.result("unlock %d" % (i + 1), True, "%.1f s" % (time.time() - start))
        load = [x for x in t.texts() if "oad key" in x]
        if load:
            start = time.time()
            t.tap(load[0], 0)
            t.board.wait_text("loaded", 25)
            t.result("load the key %d" % (i + 1), True, "%.1f s" % (time.time() - start))
            t.tap("OK", 1)
    if MENU in t.texts():
        t.tap(MENU, 1)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("test", choices=["place", "read", "hostile", "memory", "sign", "card"])
    parser.add_argument("--port", help="serial port, found by itself when left out")
    parser.add_argument("--pin", default="0000", help="PIN of the board or card (0000)")
    parser.add_argument("--out", type=Path, default=Path("."), help="folder for pictures")
    parser.add_argument("--inverted", action="store_true",
                        help="read: light codes on a dark background")
    parser.add_argument("--seconds", type=int, default=60, help="memory: how long (60)")
    parser.add_argument("--cycles", type=int, default=3, help="card: how many times (3)")
    page = parser.add_argument_group("the page with the QR code")
    page.add_argument("--http-port", type=int, default=8792)
    page.add_argument("--x", type=float, default=50, help="center, %% of the width (50)")
    page.add_argument("--y", type=float, default=50, help="center, %% of the height (50)")
    page.add_argument("--width", type=int, default=600, help="size in pixels (600)")
    page.add_argument("--dim", type=float,
                      help="brightness, 1 is white; less if it is washed out "
                           "(0.4, or 0.9 with --inverted)")
    options = parser.parse_args()
    if options.dim is None:
        # the light parts of an inverted code must not be darker than the page
        options.dim = 0.9 if options.inverted else 0.4
    options.out.mkdir(parents=True, exist_ok=True)

    tester = None
    try:
        tester = Tester(options)
        if options.test != "card":
            tester.page = Page(options.http_port, dict(
                x=options.x, y=options.y, width=options.width, dim=options.dim))
            tester.page.wait_open()
            tester.prepare()
        globals()["test_" + options.test](tester, options)
    except (DebugError, Failed) as e:
        sys.exit("error: %s" % e)
    finally:
        if tester:
            if tester.page:
                tester.page.blank()
                time.sleep(0.4)
            tester.board.close()
    if tester.failures:
        sys.exit("%d check(s) failed" % tester.failures)


if __name__ == "__main__":
    main()
