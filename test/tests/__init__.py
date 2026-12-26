from .test_keystore import *
from .test_wallets import *
from .test_sign import *
from .test_revault import *
from .test_compatibility import *
from .test_helpers import *
from .test_securechannel import *

import sys

# these load modules that only exist in MicroPython, run_native_tests.py
# imports this package too
if sys.implementation.name == "micropython":
    from .test_ui_watchonly import *
