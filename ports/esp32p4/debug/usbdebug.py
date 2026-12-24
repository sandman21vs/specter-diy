"""Debug server on the UART connector: see and control the screen by cable.

INSECURE by design, only frozen into builds with CONFIG_SPECTER_USB_DEBUG.
The other end is tools/p4debug.py. lib/display.py passes display.update()
through wrap(), so requests are handled between two frames, on every screen of
every interface, and nothing in the app has to know about it.

A request is one line of JSON after STX, answered by one frame:
    STX "P4D" kind(1) length(4, LE) crc32(4, LE) payload
Everything else on the wire is the usual log.
"""
import binascii
import json
import select
import struct
import sys
import time

import _usbdebug
import lvgl as lv

STX = b"\x02"
DEFAULT_BAUD = 115200
# go back to the default speed when the computer is gone, so that the next one
# finds the board
IDLE_MS = 10000
MAX_FRAMES = 200

_line = None
_code = []
_touches = []
_step = 0
_waiting = False
_frames = []
_recording = False
_baud = DEFAULT_BAUD
_last = 0
_drawn = 0
_label = None
_poll = select.poll()
_poll.register(sys.stdin, select.POLLIN)
_ns = {"lv": lv}


def _send(kind, payload):
    head = STX + b"P4D" + kind + struct.pack(
        "<II", len(payload), binascii.crc32(payload) & 0xFFFFFFFF)
    out = sys.stdout.buffer
    out.write(head)
    out.write(payload)


def _layers():
    d = lv.display_get_default()
    return [("sys", d.get_layer_sys()), ("top", d.get_layer_top()),
            ("screen", lv.screen_active())]


def _walk(obj, layer, res, depth):
    if obj is _label or obj.has_flag(lv.obj.FLAG.HIDDEN):
        return
    a = lv.area_t()
    obj.get_coords(a)
    name = type(obj).__name__
    text = None
    if isinstance(obj, (lv.label, lv.textarea)):
        text = obj.get_text()
    elif isinstance(obj, lv.buttonmatrix):
        text = _keys(obj)
    if text is not None or obj.has_flag(lv.obj.FLAG.CLICKABLE):
        res.append([layer, depth, name, text, a.x1, a.y1, a.x2, a.y2,
                    obj.has_flag(lv.obj.FLAG.CLICKABLE)])
    for i in range(obj.get_child_count()):
        _walk(obj.get_child(i), layer, res, depth + 1)


def _keys(matrix):
    keys = []
    while len(keys) < 100:
        try:
            text = matrix.get_button_text(len(keys))
        except Exception:
            text = None
        if text is None:
            break
        keys.append(text)
    return keys


def _find_matrix(obj, key):
    if obj.has_flag(lv.obj.FLAG.HIDDEN):
        return None
    if isinstance(obj, lv.buttonmatrix):
        keys = _keys(obj)
        if key in keys:
            return obj, keys.index(key)
    # the last child is the one in front
    for i in range(obj.get_child_count() - 1, -1, -1):
        found = _find_matrix(obj.get_child(i), key)
        if found:
            return found
    return None


def _op_ping(r):
    return None


def _op_info(r):
    import gc

    gc.collect()
    return {
        "machine": getattr(sys.implementation, "_machine", None),
        "version": sys.version,
        "uptime_ms": time.ticks_ms(), "mem_free": gc.mem_free(),
        "screen": type(lv.screen_active()).__name__, "baud": _baud,
    }


def _op_touch(r):
    """seq: [[ms to wait before, x, y, pressed], ...]"""
    global _step
    if _touches:
        raise RuntimeError("busy with the previous touch")
    _step = time.ticks_ms()
    _touches.extend(r["seq"])


def _op_touching(r):
    return bool(_touches) or _waiting


def _op_key(r):
    """Key of an on-screen keyboard. Skips the touch, see p4debug.py"""
    for _, layer in _layers():
        found = _find_matrix(layer, r["key"])
        if found:
            matrix, i = found
            matrix.set_selected_button(i)
            # same events as a finger: LVGL itself sends VALUE_CHANGED on
            # release for some keys, the screens listen to one or the other
            if not (matrix.has_button_ctrl(i, lv.buttonmatrix.CTRL.CLICK_TRIG)
                    or matrix.has_button_ctrl(i, lv.buttonmatrix.CTRL.POPOVER)):
                matrix.send_event(lv.EVENT.VALUE_CHANGED, None)
            matrix.send_event(lv.EVENT.RELEASED, None)
            return True
    raise ValueError("no key %r on the screen" % r["key"])


def _op_tree(r):
    res = []
    for name, layer in _layers():
        _walk(layer, name, res, 0)
    return res


def _op_code(r):
    if r.get("first"):
        _code.clear()
    _code.append(r["part"])


def _op_run(r):
    code = "".join(_code)
    _code.clear()
    try:
        fn = compile(code, "<usb>", "eval")
    except SyntaxError:
        exec(code, _ns)
        return None
    return repr(eval(fn, _ns))


def _op_perf(r):
    """Starts or stops recording [start in ms, duration in us] of each frame"""
    global _recording
    if r["on"]:
        _frames.clear()
    _recording = bool(r["on"])
    return [] if _recording else _frames


def _op_reboot(r):
    import machine

    _send(b"J", b'{"ok": null}')
    time.sleep_ms(50)
    machine.reset()


_OPS = {
    "ping": _op_ping, "info": _op_info, "touch": _op_touch, "touching": _op_touching,
    "key": _op_key, "tree": _op_tree, "code": _op_code, "run": _op_run,
    "perf": _op_perf, "reboot": _op_reboot,
}


def _set_baud(baud):
    global _baud
    _usbdebug.baudrate(baud)
    _baud = baud


def _handle(line):
    try:
        r = json.loads(line)
        op = r["op"]
        if op == "shot":
            w, h, data = _usbdebug.capture()
            _send(b"S", struct.pack("<HH", w, h) + data)
            return
        if op == "baud":
            _send(b"J", b'{"ok": null}')
            _set_baud(r["baud"])
            return
        res = {"ok": _OPS[op](r)}
    except Exception as e:
        res = {"error": repr(e)}
    _send(b"J", json.dumps(res).encode())


def _read():
    """Handles at most one request, the rest of the app has to go on"""
    global _line, _last
    while _poll.poll(0):
        c = sys.stdin.buffer.read(1)
        if c == STX:
            _line = bytearray()
        elif _line is None:
            continue
        elif c in b"\r\n":
            line, _line = _line, None
            _last = time.ticks_ms()
            _handle(line)
            return
        elif len(_line) < 250:
            _line.extend(c)
        else:
            _line = None


def _play_touches():
    """Sets the next touch state, once LVGL has seen the one before"""
    global _step, _waiting
    if _waiting and not _usbdebug.touch_seen():
        return
    _waiting = False
    if not _touches:
        return
    wait, x, y, pressed = _touches[0]
    if time.ticks_diff(time.ticks_ms(), _step) >= wait:
        _touches.pop(0)
        _usbdebug.touch(x, y, pressed)
        _waiting = True
        _step = time.ticks_ms()


def _warn():
    """Permanent label, above everything and transparent to touches"""
    global _label
    _label = lv.label(lv.display_get_default().get_layer_sys())
    _label.set_text("USB DEBUG - NOT SECURE")
    _label.set_style_text_font(lv.font_montserrat_16, 0)
    _label.set_style_text_color(lv.color_hex(0xFFFFFF), 0)
    _label.set_style_bg_color(lv.color_hex(0xC00000), 0)
    _label.set_style_bg_opa(lv.OPA.COVER, 0)
    _label.remove_flag(lv.obj.FLAG.CLICKABLE)
    _label.align(lv.ALIGN.BOTTOM_MID, 0, 0)


def wrap(draw):
    import udisplay

    def update(dt=30):
        global _drawn
        start = time.ticks_us()
        begin = time.ticks_ms()
        draw(dt)
        if _recording:
            spent = time.ticks_diff(time.ticks_us(), start)
            drawn = udisplay.stats(False)[2]
            if drawn != _drawn:
                _drawn = drawn
                if len(_frames) < MAX_FRAMES:
                    _frames.append([begin, spent])
        try:
            if _label is None and lv.display_get_default() is not None:
                _warn()
            _play_touches()
            _read()
            if _baud != DEFAULT_BAUD and time.ticks_diff(time.ticks_ms(), _last) > IDLE_MS:
                _set_baud(DEFAULT_BAUD)
        except Exception as e:
            sys.print_exception(e)

    return update
