import sys
sys.path.append('../src')
sys.path.append('../f469-disco/libs/common')
sys.path.insert(1, '../f469-disco/libs/common/embit/src')
sys.path.append('../f469-disco/libs/unix')
sys.path.append('../f469-disco/usermods/udisplay_f469/display_unixport')
sys.path.append('../f469-disco/tests')

# GUI-capable runner (SOURCE tab5/tests/run_tests.py:17-19 does the same):
# init the display BEFORE the tests package imports, because GUI test modules
# construct screens at import time. Requires SDL_VIDEODRIVER=dummy -- the
# root Makefile's test target sets it. Verified headless at 480x800: screen
# construction + geometry read-back work, which retires the old
# "LVGL blocks headless" deferrals.
import display
display.init()

import unittest
from tests import util

util.clear_testdir()
unittest.main('tests')
