from .test_keystore import *
from .test_wallets import *
from .test_sign import *
from .test_revault import *
from .test_compatibility import *
from .test_helpers import *
from .test_securechannel import *
from .test_qr_parts import *
from .test_base64_stream import *
from .test_wallet_loads import *
from .test_host_prefix import *

import sys

# these load modules that only exist in MicroPython, run_native_tests.py
# imports this package too
if sys.implementation.name == "micropython":
    from .test_ui_watchonly import *
    from .test_ur_decoder import *
    from .test_qr_density import *
    from .test_unlock_hosts import *
    from .test_host_recovery import *
    from .test_backup_app import *
    from .test_legacy_ur import *
