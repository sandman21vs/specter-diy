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
import rng


def _camera(keystore):
    """Noise of the image sensor. It is there even if the lens is covered."""
    import camera

    frames = []
    try:
        camera.init()
        for _ in range(3):
            # hashing the frame in place, it is 1 MB or more
            frames.append(hashlib.sha512(camera.capture()).digest())
            camera.release()
    finally:
        camera.deinit()
    # without noise two frames are the same
    if len(set(frames)) != len(frames):
        return None
    return b"".join(frames)


def _smartcard(keystore):
    """Generator of the smartcard, if the keys are kept on one."""
    applet = getattr(keystore, "applet", None)
    if applet is None or not applet.is_secure_channel_open:
        return None
    a, b = applet.get_random(), applet.get_random()
    if a == b or rng._looks_dead(a) or rng._looks_dead(b):
        return None
    return a + b


SOURCES = (("camera", _camera), ("smartcard", _smartcard))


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
