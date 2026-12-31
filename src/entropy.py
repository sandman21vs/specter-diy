"""
Extra sources of randomness for a new recovery phrase.

rng.py already mixes the generator of the chip with every touch. This adds what
the device has at hand when a key is created. The rules:

- Extra data is only hashed into the pool, together with what is there already.
  Data that is constant, broken or chosen by somebody else can't undo that.
- The chip is read after all of these. None of them can react to its bytes, and
  a dead chip generator still stops the key, whatever was collected here.
- A source that fails or repeats itself is skipped and not named on the screen.
"""
import hashlib
import math
import rng


# Bits per pixel of a picture. Below LOW it is refused, from HIGH on it is
# good. The limits of Krux and Kern for the same check.
LOW, HIGH = 3, 5
# the camera was opened here and not by the QR scanner
_opened = False


def open_camera():
    """Returns True if there is a camera to take a picture with."""
    global _opened
    try:
        import camera

        if camera.size()[0] == 0:
            camera.init()
            _opened = True
        return True
    except Exception as e:
        print("entropy: no camera", repr(e))
        return False


def close_camera():
    """Forgets the picture. The QR scanner keeps the camera if it had it."""
    global _opened
    import camera

    camera.flush()
    if _opened:
        _opened = False
        camera.deinit()


def picture_bits(picture, samples=4096):
    """
    Shannon entropy per pixel of an RGB565 picture, from a part of its pixels.
    It finds a covered lens or a blank wall. It can't tell if somebody else
    knows the picture, so it never replaces the generator of the chip.
    """
    step = max(1, len(picture) // 2 // samples) * 2
    counts, total = {}, 0
    for i in range(0, len(picture) - 1, step):
        pixel = picture[i] | picture[i + 1] << 8
        counts[pixel] = counts.get(pixel, 0) + 1
        total += 1
    return -sum(n / total * math.log(n / total) for n in counts.values()) / math.log(2)


def _camera(keystore):
    """Full frames, taken when the user presses the button."""
    if not open_camera():
        return None
    import camera

    frames = []
    try:
        for _ in range(2):
            # hashing the frame in place, it is more than 2 MB
            frames.append(hashlib.sha256(camera.capture()).digest())
            camera.release()
    finally:
        close_camera()
    # without noise two frames are the same
    if frames[0] == frames[1]:
        return None
    return b"".join(frames)


def _microphone(keystore):
    """
    An eighth of a second of both microphones, which hiss even in a silent
    room. They are off before and after. Only a hash of the sound is used.
    """
    from p4board import mic

    sound = bytearray(8192)
    try:
        mic(sound)
        # A silent room gives hundreds of different 16-bit values, a broken
        # microphone only a few.
        values = set(sound[i] | sound[i + 1] << 8 for i in range(0, len(sound), 2))
        if len(values) < 64:
            return None
        return hashlib.sha256(sound).digest()
    finally:
        for i in range(len(sound)):
            sound[i] = 0


def _smartcard(keystore):
    """Generator of the smartcard, if the keys are kept on one."""
    applet = getattr(keystore, "applet", None)
    if applet is None or not applet.is_secure_channel_open:
        return None
    a, b = applet.get_random(), applet.get_random()
    if a == b or rng._looks_dead(a) or rng._looks_dead(b):
        return None
    return a + b


SOURCES = (
    ("camera", _camera),
    ("mic", _microphone),
    ("smartcard", _smartcard),
)


def collect(keystore):
    """
    Mixes the extra sources into the pool.
    Returns the names of all sources of the next key, for the screen.
    """
    used = ["chip"]
    if rng.touched:
        used.append("touch")
    for name, read in SOURCES:
        try:
            data = read(keystore)
        except Exception as e:
            print("entropy: no", name, repr(e))
            continue
        if data:
            rng.feed(data)
            used.append(name)
    return used
