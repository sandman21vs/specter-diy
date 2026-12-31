"""Extra entropy sources: each one reaches the seed and none can weaken it."""
import os
import sys
import types
from unittest import TestCase

if sys.implementation.name != "micropython":
    from native_support import setup_native_stubs

    setup_native_stubs()

import entropy
import rng
from helpers import gen_mnemonic

CHIP = bytes(range(1, 33))


class Camera(types.ModuleType):
    def __init__(self, frames):
        super().__init__("camera")
        self.frames, self.open = list(frames), False

    def size(self):
        return (1280, 960) if self.open else (0, 0)

    def init(self):
        self.open = True

    def flush(self):
        pass

    def capture(self):
        return self.frames.pop(0)

    def release(self):
        pass

    def deinit(self):
        self.open = False


class Applet:
    is_secure_channel_open = True

    def __init__(self, answers):
        self.answers = list(answers)

    def get_random(self):
        return self.answers.pop(0)


def noise(n=2, size=5000):
    return [os.urandom(size) for _ in range(n)]


class EntropyTest(TestCase):
    def setUp(self):
        self.saved = rng.get_trng_bytes, rng.entropy_pool, rng.touched
        rng.get_trng_bytes = lambda n: CHIP[:n]

    def tearDown(self):
        rng.get_trng_bytes, rng.entropy_pool, rng.touched = self.saved
        sys.modules.pop("camera", None)

    def seed(self, frames=None, card=None, touch=b""):
        """A seed from known inputs, always from the same start."""
        rng.entropy_pool, rng.touched = b"7" * 64, bool(touch)
        if touch:
            rng.feed(touch)
        sys.modules.pop("camera", None)
        if frames is not None:
            sys.modules["camera"] = self.camera = Camera(frames)
        keystore = types.SimpleNamespace()
        if card is not None:
            keystore.applet = Applet(card)
        self.used = entropy.collect(keystore)
        return gen_mnemonic(24)

    def test_every_source_changes_the_seed(self):
        frames, card = noise(), noise(2, 32)
        base = self.seed(frames, card, b"touch")
        self.assertEqual(self.used, ["chip", "touch", "camera", "smartcard"])
        self.assertEqual(self.seed(frames, card, b"touch"), base)
        self.assertNotEqual(self.seed(noise(), card, b"touch"), base)
        self.assertNotEqual(self.seed(frames, noise(2, 32), b"touch"), base)
        self.assertNotEqual(self.seed(frames, card, b"other"), base)
        rng.get_trng_bytes = lambda n: CHIP[::-1][:n]
        self.assertNotEqual(self.seed(frames, card, b"touch"), base)

    def test_one_good_source_is_enough(self):
        # everything else is known to the attacker
        known_frames, known_card = noise(), noise(2, 32)
        for good in ("chip", "touch", "camera", "smartcard"):
            seeds = set()
            for _ in range(300):
                if good == "chip":
                    rng.get_trng_bytes = os.urandom
                seeds.add(self.seed(
                    noise() if good == "camera" else known_frames,
                    noise(2, 32) if good == "smartcard" else known_card,
                    os.urandom(16) if good == "touch" else b"touch",
                ))
                rng.get_trng_bytes = lambda n: CHIP[:n]
            self.assertEqual(len(seeds), 300, good)

    def test_frozen_camera_and_dead_card_are_not_named(self):
        self.seed([b"same" * 100] * 2, [b"\x00" * 32, b"\x00" * 32])
        self.assertEqual(self.used, ["chip"])
        same = os.urandom(32)
        self.seed(None, [same, same])
        self.assertEqual(self.used, ["chip"])

    def test_failing_source_is_skipped_and_the_camera_closed(self):
        self.seed([b"a"], [])
        self.assertEqual(self.used, ["chip"])
        self.assertFalse(self.camera.open)

    def test_closed_card_is_not_asked(self):
        applet = Applet([])
        applet.is_secure_channel_open = False
        self.assertEqual(
            entropy.collect(types.SimpleNamespace(applet=applet))[-1:],
            ["touch"] if rng.touched else ["chip"],
        )

    def test_dead_chip_stops_the_key_even_with_good_extras(self):
        rng.get_trng_bytes = lambda n: b"\x00" * n
        with self.assertRaises(rng.RNGError):
            self.seed(noise(), noise(2, 32), b"touch")

    def test_camera_of_the_qr_scanner_stays_open(self):
        sys.modules["camera"] = camera = Camera(noise())
        camera.init()
        self.assertEqual(entropy.collect(types.SimpleNamespace())[-1], "camera")
        self.assertTrue(camera.open)

    def test_no_camera_is_not_an_error(self):
        sys.modules.pop("camera", None)
        self.assertFalse(entropy.open_camera())

    def test_picture_levels(self):
        size = 440 * 440 * 2
        self.assertLess(entropy.picture_bits(bytes(size)), entropy.LOW)
        self.assertLess(entropy.picture_bits(b"\x12\x34" * (size // 2)), entropy.LOW)
        self.assertLess(entropy.picture_bits(b"\x00\x00\x41\x08\x20\x00" * 60000), entropy.LOW)
        self.assertGreater(entropy.picture_bits(os.urandom(size)), entropy.HIGH)
