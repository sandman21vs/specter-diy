"""Which port the Specter USB protocol of the ESP32-P4 board answers on."""
import importlib.util
import os
import sys
import types
from unittest import TestCase
from unittest.mock import patch

PYB = os.path.join(
    os.path.dirname(__file__), "..", "..", "ports", "esp32p4", "lib", "pyb.py"
)


class Port:
    def __init__(self):
        self.rx, self.tx, self.opened = b"", b"", True

    def any(self):
        return len(self.rx)

    def is_open(self):
        return self.opened

    def read(self, n=-1):
        n = len(self.rx) if n < 0 else n
        res, self.rx = self.rx[:n], self.rx[n:]
        return res or None

    def write(self, data):
        # like the real ones, takes only a part
        self.tx += bytes(data[:5])
        return min(5, len(data))

    def deinit(self):
        self.opened = False


class UsbPortsTest(TestCase):
    def setUp(self):
        self.uart, self.cdc = Port(), Port()
        machine = types.ModuleType("machine")
        machine.UART = lambda *a, **k: self.uart
        machine.idle = lambda: None
        machine.USBDevice = object
        self.machine = machine
        micropython = types.ModuleType("micropython")
        micropython.const = lambda x: x
        device = types.ModuleType("usb.device")
        device.get = lambda: types.SimpleNamespace(init=lambda *a, **k: None)
        usb = types.ModuleType("usb")
        usb.device = device
        modules = {
            "machine": machine, "micropython": micropython,
            "usb": usb, "usb.device": device,
        }
        patcher = patch.dict(sys.modules, modules)
        patcher.start()
        self.addCleanup(patcher.stop)
        spec = importlib.util.spec_from_file_location("p4_pyb", PYB)
        self.pyb = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.pyb)
        self.pyb.time = types.SimpleNamespace(
            ticks_ms=lambda: 0, ticks_diff=lambda a, b: a - b
        )
        self.pyb._usb_cdc = self.cdc
        self.vcp = self.pyb.USB_VCP()

    def test_answers_on_the_port_of_the_last_command(self):
        self.pyb.usb_mode("VCP")
        self.uart.rx = b"one"
        self.assertEqual(self.vcp.read(64), b"one")
        self.assertEqual(self.vcp.write(b"long answer"), 11)
        self.assertEqual((self.uart.tx, self.cdc.tx), (b"long answer", b""))
        self.cdc.rx = b"two"
        self.assertEqual(self.vcp.read(64), b"two")
        self.vcp.write("ok")
        self.assertEqual((self.uart.tx, self.cdc.tx), (b"long answer", b"ok"))

    def test_only_native_usb_when_the_console_has_the_uart(self):
        def busy(*args, **kwargs):
            raise ValueError("REPL UART buffer size is fixed")

        self.machine.UART = busy
        self.pyb.usb_mode("VCP")
        self.uart.rx = b"one"
        self.assertIsNone(self.vcp.read(64))
        self.assertTrue(self.vcp.isconnected())
        self.cdc.opened = False
        self.assertFalse(self.vcp.isconnected())

    def test_only_uart_without_native_usb(self):
        # release build
        del self.machine.USBDevice
        self.pyb._usb_cdc = None
        sys.modules["usb.device"].get = None
        self.assertFalse(self.vcp.isconnected())
        self.pyb.usb_mode("VCP")
        self.uart.rx = b"one"
        self.assertEqual(self.vcp.read(64), b"one")
        self.vcp.write("ok")
        self.assertEqual(self.uart.tx, b"ok")
        self.assertIsNone(self.vcp.read(64))
        self.pyb.usb_mode(None)
        self.assertFalse(self.vcp.isconnected())

    def test_uart_is_silent_while_usb_is_disabled(self):
        self.uart.rx = b"one"
        self.pyb.usb_mode(None)
        self.assertFalse(self.vcp.isconnected())
        self.assertIsNone(self.vcp.read(64))
        self.pyb.usb_mode("VCP")
        self.assertTrue(self.vcp.isconnected())
        self.pyb.usb_mode(None)
        self.assertFalse(self.uart.opened)
        self.assertFalse(self.vcp.isconnected())
