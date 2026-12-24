# manifest.py plus the debug server, see CONFIG_SPECTER_USB_DEBUG.
import os

include("manifest.py")
freeze(os.path.abspath("../../debug"))
