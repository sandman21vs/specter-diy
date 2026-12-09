"""GUI source scan: no base-form align() calls.

LVGL9's binding exposes align(ALIGN, x, y) -- no base object -- and
align_to(base, ALIGN, x, y) for base-relative alignment. LVGL6's
lv_obj_align took a base; the LVGL9 migration converted most call
sites but left 8 base-form `.align(target, ...)` calls in
transaction.py, which raise "TypeError: function takes 4 positional
arguments but 5 were given" at runtime on any transaction screen
whose inputs carry a sequence field -- user-reported 2026-12-09 on a
multipart PSBT scanned with the Tab5 camera. The screens cannot be
instantiated headless (no display init in this unix suite), so this
scan is the regression guard: every `.align(` under src/gui must take
lv.ALIGN as its first argument.
"""

import os

from unittest import TestCase


def _iter_py_files(base):
    for name in os.listdir(base):
        path = base + "/" + name
        if name.endswith(".py"):
            yield path
        else:
            try:
                os.listdir(path)
            except OSError:
                continue
            for sub in _iter_py_files(path):
                yield sub


class TestNoBaseFormAlignCalls(TestCase):
    ROOT = "../src/gui"  # run_tests.py runs with CWD=test/

    def _offenders(self):
        found = []
        for path in _iter_py_files(self.ROOT):
            with open(path) as f:
                for lineno, line in enumerate(f, 1):
                    start = 0
                    while True:
                        i = line.find(".align(", start)
                        if i < 0:
                            break
                        start = i + 7
                        rest = line[i + 7:].lstrip()
                        if not rest.startswith("lv."):
                            found.append("%s:%d: %s" % (path, lineno, line.strip()))
        return found

    def test_no_base_form_align_calls(self):
        offenders = self._offenders()
        self.assertTrue(
            not offenders,
            "base-form align() calls (LVGL6 style) would TypeError at runtime: %r"
            % (offenders,),
        )