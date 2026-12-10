"""Static regression gate: no PRNG (random) imports in the frozen source trees.

Ported from SOURCE (tab5-esp tab5/tests/no_prng_import.py). The device must
never pull in CPython's ``random`` module: it is not frozen, so a stray import
would either fail at runtime on-device or -- worse -- silently substitute a
non-cryptographic PRNG for the hardware rng. This gate scans the source trees
for ``import random`` / ``from random import`` and fails on any hit. It must
pass as-is (there are currently zero hits); it exists so a future edit cannot
slip a PRNG import past review.

Path adaptation: SOURCE derives the repo root from ``__file__`` and scans
``tab5/src`` plus the ``*/src`` subtrees of ``tab5/libs``. The unix runner
executes with CWD=test/ (the existing TARGET scans in test_layout_seam.py /
test_gui_align_form.py use ``../src``), and ``__file__`` derivation is fragile
here (the module is imported as ``tests.test_no_prng_import``), so this scans
the fixed relative roots ``../src`` and ``../f469-disco/libs/common``
recursively. MicroPython's ``re`` has no MULTILINE flag and ``\\b`` does not
work at end of string, so the pattern matches per line (``re.match`` is
anchored at line start) and guards the word end with a negated identifier
class or EOL -- this keeps ``import randomx``, comments and strings from
matching. ``os.walk`` may not exist, so the walk is ``os.listdir``-based with
an ``OSError`` guard on directories.

Allowlist: SOURCE allows embit's CPython-only ``util/key.py`` (reached only
from the CPython branch of ``embit/util/secp256k1.py``; on MicroPython embit
uses the C secp256k1 usermod, so key.py is never imported or frozen). TARGET's
embit tree (``f469-disco/libs/common/embit/``) has no ``util/key.py`` and zero
PRNG hits, so the allowlist mechanism is kept but is empty/inert here.
"""

import os
import re
import unittest


# Scan roots, relative to CWD=test/ (the unix runner's working directory).
SCAN_ROOTS = ("../src", "../f469-disco/libs/common")

# Match per line; guard the word end with a negated identifier class or EOL so
# "import randomx" / comments / strings do not match.
PRNG_IMPORT = re.compile(
    r"\s*(import\s+random|from\s+random\s+import)([^a-zA-Z0-9_]|$)"
)

# SOURCE exempts embit's CPython-only util/key.py. TARGET's embit tree has no
# such file (verified: zero PRNG hits), so this is empty/inert; the mechanism
# is kept so a future vendored CPython-only fallback can be exempted without
# touching the scan.
ALLOWLIST = ()


def _is_dir(path):
    try:
        os.listdir(path)
        return True
    except OSError:
        return False


def _walk(base):
    """Yield (path, is_dir) for every entry under base; __pycache__ skipped."""
    stack = [base]
    while stack:
        d = stack.pop()
        try:
            names = os.listdir(d)
        except OSError:
            continue
        for name in names:
            if name == "__pycache__":
                continue
            path = d + "/" + name
            is_dir = _is_dir(path)
            if is_dir:
                stack.append(path)
            yield path, is_dir


def _imports_prng(path):
    try:
        with open(path, "r") as f:
            for line in f:
                if PRNG_IMPORT.match(line):
                    return True
    except OSError:
        return False
    return False


def _prng_hits():
    hits = []
    for root in SCAN_ROOTS:
        for path, is_dir in _walk(root):
            if not is_dir and path.endswith(".py") and _imports_prng(path):
                hits.append(path)
    return hits


class TestNoPrngImport(unittest.TestCase):
    def test_no_prng_imports(self):
        hits = [h for h in _prng_hits() if h not in ALLOWLIST]
        self.assertTrue(
            not hits, "PRNG import(s) found: %s" % ", ".join(hits)
        )