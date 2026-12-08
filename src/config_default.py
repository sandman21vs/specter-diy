import sys
import os

# Precisa concordar com platform.py. A forma antiga, sys.platform != "pyboard",
# classificava qualquer alvo novo como simulador -- no ESP32 isso fazia o
# config tentar criar "./fs" numa placa.
simulator = sys.platform in ("linux", "darwin")

# to overwrite these settings create a config.py file

if simulator:
    if len(sys.argv) > 1:
        storage_root = sys.argv[1]
    else:
        storage_root = "./fs"
    try:
        os.mkdir(storage_root)
    except:
        pass

else:
    # Board-identity seam, same as platform.py: the tab5board module exists
    # only in M5Stack Tab5 builds. The standalone Tab5 port kept app state
    # under /fs; every other on-device target uses the root of its single
    # internal filesystem (Waveshare convention).
    try:
        import tab5board
        storage_root = "/fs"
    except ImportError:
        storage_root = ""

# pin that triggers QR code
# if command mode failed
QRSCANNER_TRIGGER = "D2"

# UART the serial QR scanner module is wired to. Boards without one can be
# detected through this name -- see _qr_scanner_present() in main.py.
QRSCANNER_UART = "YA"
