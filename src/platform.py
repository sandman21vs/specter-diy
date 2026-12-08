# detect if it's a hardware device or linuxport
import sys
import os
import pyb
import gc

simulator = (sys.platform in ["linux", "darwin"])
# ESP32-P4 (Waveshare 4.3-C). Roda em hardware, mas nao e um STM32: nao ha
# modulo `stm`, nem registradores do Cortex-M, nem os option bytes que as
# funcoes de protecao liam.
esp32 = (sys.platform == "esp32")

# Board-identity seam: the `tab5board` module exists only in M5Stack Tab5
# builds (compiled in by ports/esp32p4/components/tab5board), so its presence
# is the signal until a board-name API exists on every board. Importing it
# has no hardware side effects -- it only exposes panel/touch/I2C helpers.
try:
    import tab5board
    _tab5 = True
except ImportError:
    _tab5 = False

# Panel-resolution seam, re-exported by gui.common (every screen does
# arithmetic with these, so they must be plain ints). Values match what each
# board's display stack actually drives:
#   unix simulator, Waveshare 4.3-C, STM32F469 Discovery: 480x800 portrait
#   M5Stack Tab5: 720x1280 portrait (tab5board.size())
if simulator:
    HOR_RES = 480
    VER_RES = 800
elif esp32:
    if _tab5:
        HOR_RES, VER_RES = tab5board.size()
    else:
        # Waveshare 4.3-C: the panel is fixed at 480x800 portrait (lvgl_p4).
        HOR_RES = 480
        VER_RES = 800
else:
    # STM32F469 Discovery: 480x800 portrait (udisplay_f469).
    HOR_RES = 480
    VER_RES = 800


# Build metadata injected at boot time. Defaults represent the minimum
# information we can know without platform-specific boot scripts.
bootloader_locked = None
build_type = "unknown"

if simulator:
    build_type = "unix"
    bootloader_locked = False

try:
    import config
except:
    import config_default as config

if not simulator:
    import sdram

    sdram.init()
    if esp32:
        # Sem acesso a registradores do STM32 aqui; as funcoes que dependiam
        # disso tem ramo proprio mais abaixo.
        stm = None
        # MicroPython brings the native USB port up with its REPL on it. Turn it
        # off before any screen is shown: otherwise anyone plugging the board
        # into a computer while it waits for the PIN gets a Python console. The
        # Specter USB port is enabled later, from the USB host settings.
        try:
            pyb.usb_mode(None)
        except Exception as e:
            print("usb:", e)
    else:
        import stm
else:
    _PREALLOCATED = bytearray(0x100000)
    stm = None

# injected by the boot.py
i2c = None # I2C to talk to the battery


class CriticalErrorWipeImmediately(Exception):
    """
    This exception should be raised when device needs to be wiped
    because something terrible happened
    """

    pass


def maybe_mkdir(path):
    try:
        os.mkdir(path)
    except:
        pass
    if not simulator:
        os.sync()


class SDCard:
    _mounted = False

    def __init__(self, sd = None, led = None):
        self._sd = sd
        self._led = led
        if led is not None:
            led.off()

    @property
    def is_present(self):
        """
        Checks if SD card is inserted
        """
        # simulator
        if self._sd is None:
            return True
        return self._sd.present()

    def mount(self):
        """Mounts SD card"""
        if not self.is_present:
            raise RuntimeError("SD card is not present")
        if self._sd is None:
            return
        if self._led is not None:
            self._led.on()
        self._sd.power(True)
        # Mount at the same path the rest of the class (and the keystore's
        # sdpath) derive from fpath() -- hardcoding "/sd" only worked while
        # storage_root was empty and stranded the card away from fpath("/sd")
        # on boards with a storage root (Tab5: /fs/sd).
        os.mount(self._sd, fpath("/sd"))
        self._mounted = True

    def open(self, filename, *args, **kwargs):
        return open(
            fpath("/sd/" + filename.lstrip("/")),
            *args, **kwargs
        )

    def file_exists(self, filename) -> bool:
        return file_exists(fpath("/sd/" + filename.lstrip("/")))

    def unmount(self):
        """Unmounts SD card"""
        # sync file system before unmounting
        if not self._mounted:
            return
        self._mounted = False
        if self._sd is None:
            return
        os.sync()
        os.umount(fpath("/sd"))
        self._sd.power(False)
        if self._led is not None:
            self._led.off()

    def __enter__(self):
        self.mount()
        return self

    def __exit__(self, *args, **kwargs):
        self.unmount()


def fpath(fname):
    """A small function to avoid % storage_root everywhere"""
    return "%s%s" % (config.storage_root, fname)


if simulator:
    # create folders for simulator
    maybe_mkdir(config.storage_root)
    maybe_mkdir(fpath("/flash"))
    maybe_mkdir(fpath("/qspi"))
    maybe_mkdir(fpath("/sd"))
    sdcard = SDCard(None, None)
elif esp32:
    # A placa tem um unico sistema de arquivos interno montado em "/". Os dois
    # caminhos que o app espera viram diretorios dentro dele, preservando a
    # separacao logica que o F469 tinha entre flash interna e QSPI.
    # On a freshly formatted volume the storage root itself may not exist yet
    # (Tab5 keeps app state under /fs and maybe_mkdir is not recursive), so
    # create it first; for an empty root this is a harmless swallowed failure.
    maybe_mkdir(config.storage_root)
    maybe_mkdir(fpath("/flash"))
    maybe_mkdir(fpath("/qspi"))
    if _tab5:
        # O microSD da Tab5 e um barramento SPI dedicado (slot 2), nao o
        # SDMMC que o pyb.SDCard embrulha -- pyb.SDCard() falharia aqui. O
        # wrapper SDCard acima chama present()/power() no objeto interno e o
        # passa a os.mount(), que exige o protocolo de block device simples
        # (readblocks/writeblocks/ioctl de dois argumentos); o adaptador da
        # exatamente essa interface delegando para machine.SDCard. A
        # construcao do barramento nao toca o cartao (o probe e lazy, no
        # primeiro info()/readblocks), entao boot sem cartao nao excepciona:
        # is_present fica False e o app trata. Sem LED de cartao nesta placa.
        # Hot-plug completo e para uma fase posterior.
        class _Tab5SDCard:
            def __init__(self):
                import machine
                self._sd = None
                try:
                    self._sd = machine.SDCard(
                        slot=2,  # host SPI (slots 0-1 sao SDMMC nativo)
                        miso=machine.Pin(39),
                        mosi=machine.Pin(44),
                        sck=machine.Pin(43),
                        cs=machine.Pin(42),
                    )
                except (OSError, ValueError, AttributeError):
                    self._sd = None

            def present(self):
                if self._sd is None:
                    return False
                try:
                    # info() inicializa o cartao e levanta OSError quando
                    # nenhum esta presente.
                    self._sd.info()
                    return True
                except OSError:
                    return False

            def power(self, state):
                # O slot SPI nao tem controle de energia; o cartao permanece
                # inicializado entre mount/unmount.
                pass

            def readblocks(self, block_num, buf):
                return self._sd.readblocks(block_num, buf)

            def writeblocks(self, block_num, buf):
                return self._sd.writeblocks(block_num, buf)

            def ioctl(self, op, arg):
                return self._sd.ioctl(op, arg)

        sdcard = SDCard(_Tab5SDCard(), None)
    else:
        sdcard = SDCard(pyb.SDCard(), pyb.LED(4))
else:
    storage_root = ""
    sdcard = SDCard(pyb.SDCard(), pyb.LED(4))

def get_git_info():
    """Return repository metadata embedded into the firmware build."""

    repo = "unknown"
    branch = "unknown"
    commit = "unknown"

    try:
        from git_info import REPOSITORY, BRANCH, COMMIT

        if REPOSITORY:
            repo = REPOSITORY
        if BRANCH:
            branch = BRANCH
        if COMMIT:
            commit = COMMIT
    except:
        pass

    return repo, branch, commit


def get_version() -> str:
    # version is coming from boot.py if running on the hardware
    try:
        ver = version.split(">")[1].split("</")[0]
        major = int(ver[:2])
        minor = int(ver[2:5])
        patch = int(ver[5:8])
        rc = int(ver[8:])
        ver = "%d.%d.%d" % (major, minor, patch)
        if rc != 99:
            ver += "-rc%d" % rc
        return ver
    except:
        return "unknown"


def get_bootloader_lock_status() -> str:
    if bootloader_locked is True:
        return "locked"
    if bootloader_locked is False:
        return "unlocked"
    return "unknown"


def get_build_type() -> str:
    return build_type


def get_firmware_boot_mode() -> str:
    """Return boot mode based on the current vector table address."""

    if simulator:
        return "simulator"

    if esp32:
        # O equivalente ao VTOR aqui e saber de qual particao a app subiu.
        try:
            import esp32 as _esp32

            running = _esp32.Partition(_esp32.Partition.RUNNING)
            return running.info()[4]
        except Exception:
            return "unknown"

    try:
        vtor = stm.mem32[0xE000ED08]
    except Exception:
        return "unknown"

    if vtor >= 0x08020000:
        return "bootloader"
    if vtor >= 0x08000000:
        return "open"
    return "unknown"


def get_flash_read_protection_status() -> str:
    """Return human readable read protection status."""

    if simulator:
        return "not applicable"

    if esp32:
        # Nao ha API para ler eFuses a partir do MicroPython, e o estado de
        # Secure Boot / flash encryption vive neles. Reportar o que o perfil de
        # build pretendia seria afirmar em tempo de execucao algo que nao foi
        # verificado -- justamente o tipo de coisa que nao se faz num readout
        # de seguranca de carteira. Ate existir leitura real, "unknown".
        return "unknown"

    try:
        option_control = stm.mem32[0x40023C14]
    except Exception:
        return "unknown"

    read_level = (option_control >> 8) & 0xFF

    if read_level == 0xAA:
        return "disabled"
    if read_level == 0xCC:
        return "enabled (level 2)"
    return "enabled (level 1)"


def get_flash_write_protection_status() -> str:
    """Return human readable write protection status."""

    if simulator:
        return "not applicable"

    if esp32:
        # Nao ha API para ler eFuses a partir do MicroPython, e o estado de
        # Secure Boot / flash encryption vive neles. Reportar o que o perfil de
        # build pretendia seria afirmar em tempo de execucao algo que nao foi
        # verificado -- justamente o tipo de coisa que nao se faz num readout
        # de seguranca de carteira. Ate existir leitura real, "unknown".
        return "unknown"

    try:
        option_control = stm.mem32[0x40023C14]
    except Exception:
        return "unknown"

    lower = (option_control >> 16) & 0xFFFF
    upper = 0xFFFF

    if stm is not None:
        try:
            option_control_1 = stm.mem32[0x40023C18]
            upper = option_control_1 & 0xFFFF
        except Exception:
            pass

    if lower == 0xFFFF and upper == 0xFFFF:
        return "disabled"
    return "enabled"

def mount_sdram():
    path = fpath("/ramdisk")
    if simulator:
        # not a real RAM on simulator
        maybe_mkdir(path)
        # cleanup
        delete_recursively(path)
    else:
        bdev = sdram.RAMDevice(512)
        os.VfsFat.mkfs(bdev)
        os.mount(bdev, path)
    return path

def get_preallocated_ram():
    """Returns pointer and size of preallocated memory"""
    if simulator:
        import uctypes
        return uctypes.addressof(_PREALLOCATED), len(_PREALLOCATED)
    else:
        return sdram.preallocated_ptr(), sdram.preallocated_size()

def sync():
    try:
        os.sync()
    except:
        pass


def file_exists(fname: str) -> bool:
    try:
        with open(fname, "rb"):
            pass
        return True
    except:
        return False


def delete_recursively(path, include_self=False):
    # remove trailing slash
    if path is None:
        raise RuntimeError("Path is not specified")
    path = path.rstrip("/")
    files = os.ilistdir(path)
    for _file in files:
        if _file[0] in [".", ".."]:
            continue
        f = "%s/%s" % (path, _file[0])
        # regular file
        if _file[1] == 0x8000:
            os.remove(f)
        # directory
        elif _file[1] == 0x4000:
            delete_recursively(f)
            os.rmdir(f)

    files = os.ilistdir(path)
    num_of_files = sum(1 for _ in files)
    if (num_of_files == 2 and simulator) or num_of_files == 0:
        """
        Directory is empty - it contains exactly 2 directories -
        current directory and parent directory (unix) or
        0 directories (stm32)
        """
        if include_self:
            os.rmdir(path)
        return True
    raise RuntimeError("Failed to delete folder %s" % path)


if not simulator:
    stlk = pyb.UART("YB", 9600)

def enable_usb():
    pyb.usb_mode("VCP")

def disable_usb():
    pyb.usb_mode(None)

def set_usb_mode(dev=False, usb=False):
    if simulator:
        print("dev:", dev, ", usb:", usb)
    # now get correct mode
    if usb: # and not dev:
        pyb.usb_mode("VCP")
        if not simulator:
            os.dupterm(None, 0)
            os.dupterm(None, 1)
    # elif usb and dev:
    #     pyb.usb_mode("VCP+MSC")
    #     if not simulator:
    #         # duplicate repl to stlink
    #         # as usb is busy for communication
    #         os.dupterm(stlk, 0)
    #         os.dupterm(None, 1)
    # elif not usb and dev:
    #     pyb.usb_mode("VCP+MSC")
    #     usb = pyb.USB_VCP()
    #     if not simulator:
    #         os.dupterm(None, 0)
    #         os.dupterm(usb, 1)
    else:
        pyb.usb_mode(None)
        if not simulator:
            os.dupterm(None, 0)
            os.dupterm(None, 1)


def reboot():
    if simulator:
        sys.exit()
    else:
        pyb.hard_reset()


def wipe():
    """
    Blocks map in disco board
    0: MBR
    1   - 255:   reserved
    256 - 447:   internal flash
    448 - 33215: QSPI
    """
    # Tamper path: wipe /flash and /qspi, then reboot. A failed or partial
    # delete must NOT be silently reported as success: the old `except: pass`
    # swallowed it and rebooted as if the wipe had succeeded, leaving secrets
    # on flash. The tamper path still reboots regardless (the decision is to
    # propagate/report, not abort the reboot), but each failure is printed to
    # the serial console and returned so it is observable instead of vanishing.
    # Each path is attempted independently so one failure does not skip the
    # other (the old single try/except stopped at the first failure).
    failed = []
    for path in (fpath("/flash"), fpath("/qspi")):
        try:
            delete_recursively(path)
        except Exception as e:
            failed.append((path, str(e)))
            print("Wipe FAILED for %s: %s" % (path, e))
    if esp32:
        # /flash e /qspi sao diretorios dentro do unico sistema de arquivos
        # interno, nao volumes montados: ja foram apagados acima. Sobrescrever
        # a particao inteira com bytes aleatorios exige desmontar a raiz de
        # onde este codigo esta rodando, o que nao da para fazer de dentro.
        #
        # NAO IMPLEMENTADO. Apagamento seguro nesta placa precisa acontecer no
        # bootloader, e ate la o wipe aqui e apenas remocao de arquivos.
        reboot()
        return failed

    # on real hardware overwrite flash with random data
    if not simulator:
        os.umount("/flash")
        os.umount("/qspi")
        f = pyb.Flash()
        block_size = f.ioctl(5, None)
        # wipe internal flash with random bytes
        for i in range(256, 450):
            b = os.urandom(block_size)
            f.writeblocks(i, b)
            del b
            gc.collect()
    # mpy will reformat fs on reboot
    reboot()
    return failed


def usb_connected():
    if simulator:
        return True
    if esp32:
        # No VBUS line reaches the P4 on this board; the native USB port counts
        # as connected once a host has configured the Specter serial port.
        return pyb.USB_VCP().isconnected()
    return bool(pyb.Pin.board.USB_VBUS.value())

BATTERY_TABLE = [
    (4.2,  100),
    (4.0,  75),
    (3.85, 50),
    (3.75, 35),
    (3.6,  0),
]

# Waveshare ESP32-P4 4.3-C: BAT --[200k]-- BAT_ADC --[100k]-- GND on GPIO20
# (ADC1 channel 4), as read by Kern's bsp_common/pmic_adc.c on the same board.
_BAT_ADC_PIN = 20
_BAT_DIVIDER = 3
# The divider node is noisy; Kern averages 16 samples too.
_BAT_SAMPLES = 16
# Below this the pin is not following a Li-ion cell: no battery connected.
_BAT_MIN_VOLTAGE = 2.5
# Three states instead of a percentage. Voltage is not a state of charge, so
# finer steps would only flicker; full from 3.7 V, half from 3.5 V, below that
# empty. The levels map to the GUI's full, half and empty battery icons.
_BAT_LEVELS = (
    (3.7, 100),
    (3.5, 50),
)
_bat_adc = None


def _esp32_battery_status():
    global _bat_adc
    try:
        if _bat_adc is None:
            import machine
            # 11 dB is the widest range (MicroPython maps it to the P4's 12 dB);
            # a full 4.2 V cell puts 1.4 V on the pin.
            _bat_adc = machine.ADC(machine.Pin(_BAT_ADC_PIN), atten=machine.ADC.ATTN_11DB)
        total = 0
        for _ in range(_BAT_SAMPLES):
            total += _bat_adc.read_uv()
        voltage = total / _BAT_SAMPLES * _BAT_DIVIDER / 1e6
    except Exception as e:
        print("battery:", e)
        return None, None
    if voltage < _BAT_MIN_VOLTAGE:
        return None, None
    level = 0
    for threshold, value in _BAT_LEVELS:
        if voltage >= threshold:
            level = value
            break
    # No charger status or VBUS sense is wired to the P4 on this board, so
    # whether it is charging is unknown.
    return level, None


# --- Tab5 power hardware: INA226 fuel gauge + PI4IOE2 expander ------------
# Ported from the standalone Tab5 port's platform layer (platform_tab5.py
# power section), adapted to the tab5board I2C API (i2c_read/i2c_write use the
# same register-pointer shape as SOURCE's udisplay.i2c_read/write). Reachable
# only on Tab5 builds via the _tab5 seam; the Waveshare ADC path above and all
# non-Tab5 branches are untouched.

INA226_ADDR = 0x41
INA226_BUS_V_REG = 0x02
# A real 2S pack sits in this window; with no battery the bus node floats
# outside it (and can also jump sample-to-sample), so hide the indicator when a
# reading is out of range or unstable (see _tab5_battery_status).
BAT_BUS_MIN_MV = 5500
BAT_BUS_MAX_MV = 9000
# A real 2S pack changes slowly; with no battery the bus node floats and jumps
# sample-to-sample (the level would flicker 100%/0%). Hide the indicator when
# consecutive readings differ by more than this.
BAT_BUS_STABILITY_MV = 300
# Last accepted bus voltage, for the no-battery stability check.
_last_bus_mv = None
PIOE2_ADDR = 0x44
# PI4IOE5V6408 register map (M5 Tab5 BSP).
PIOE2_CHIP_RESET_REG = 0x01
PIOE2_IO_DIR_REG = 0x03
PIOE2_OUT_SET_REG = 0x05
PIOE2_IN_REG = 0x06
PIOE2_OUT_H_IM_REG = 0x07
PIOE2_IN_DEF_STA_REG = 0x09
PIOE2_PULL_EN_REG = 0x0B
PIOE2_PULL_SEL_REG = 0x0D
PIOE2_INT_MASK_REG = 0x11


def pi4ioe2_init(write, read):
    """Configure the PI4IOE5V6408-2 expander (0x44) per the M5 Tab5 BSP.

    P6 (CHG_STAT) becomes an input with pull-up and default-high; the
    charger enable (P7 CHG_EN) and USB 5 V rail (P3) are driven high so the
    IP2326 charges as soon as USB power is present. P0 (WLAN_PWR_EN) stays
    low: that P0-low IS the boot-time C6 radio cut (re-asserted with a
    read-back confirmation by tab5board.radio_off() at import -- this port has
    no wlan module; the BSP C function is the standalone port's wlan.disable()
    equivalent).
    """
    write(PIOE2_ADDR, PIOE2_CHIP_RESET_REG, bytes((0xFF,)))
    read(PIOE2_ADDR, PIOE2_CHIP_RESET_REG, 1)
    write(PIOE2_ADDR, PIOE2_IO_DIR_REG, bytes((0b10111001,)))
    write(PIOE2_ADDR, PIOE2_OUT_H_IM_REG, bytes((0b00000110,)))
    write(PIOE2_ADDR, PIOE2_PULL_SEL_REG, bytes((0b10111001,)))
    write(PIOE2_ADDR, PIOE2_PULL_EN_REG, bytes((0b11111001,)))
    write(PIOE2_ADDR, PIOE2_IN_DEF_STA_REG, bytes((0b01000000,)))
    write(PIOE2_ADDR, PIOE2_INT_MASK_REG, bytes((0b10111111,)))
    write(PIOE2_ADDR, PIOE2_OUT_SET_REG, bytes((0b10001000,)))


def battery_status_from(read):
    """Map raw I2C reads to (level 0-100, charging).

    read(addr, reg, n) -> bytes. The pack is 2S (NP-F550): the INA226 bus
    voltage is halved per cell, then mapped 3.30-4.15 V/cell -> 0-100 %.
    Charging is read from the IP2326 charge-status output on PI4IOE2 P6
    (BAT_STAT): high during constant-current charging, low while trickle,
    full, or running on battery. Using the charger's own status avoids the
    INA226 shunt, whose current flows in both directions and would read
    "charging" while the device discharges.
    """
    v = read(INA226_ADDR, INA226_BUS_V_REG, 2)
    bus_mv = ((v[0] << 8 | v[1]) * 5) // 4  # INA226: raw * 1.25 mV
    cell_mv = bus_mv // 2
    level = (cell_mv - 3300) * 100 // (4150 - 3300)
    if level < 0:
        level = 0
    elif level > 100:
        level = 100
    inp = read(PIOE2_ADDR, PIOE2_IN_REG, 1)[0]
    charging = bool((inp >> 6) & 1)  # P6: IP2326 BAT_STAT, high in CC
    return (level, charging)


def _tab5_battery_status(read=None):
    """Return (level, charging), or (None, None) to hide the indicator.

    read(addr, reg, n) -> bytes; defaults to the tab5board I2C helper (the
    _tab5 seam guarantees the module exists when this is dispatched). Besides
    the bus/device error case, the indicator is hidden when the bus voltage is
    outside the valid 2S window (BAT_BUS_MIN_MV..BAT_BUS_MAX_MV) or jumps more
    than BAT_BUS_STABILITY_MV between samples: either means the pack node is
    floating, i.e. no battery is installed (a real pack stays in range and
    changes slowly, so neither fires for a seated battery).
    """
    global _last_bus_mv
    if read is None:
        read = tab5board.i2c_read
    try:
        v = read(INA226_ADDR, INA226_BUS_V_REG, 2)
        bus_mv = ((v[0] << 8 | v[1]) * 5) // 4
    except (OSError, ValueError):
        return (None, None)  # bus/device error: hide the indicator
    in_range = BAT_BUS_MIN_MV <= bus_mv <= BAT_BUS_MAX_MV
    stable = _last_bus_mv is None or abs(bus_mv - _last_bus_mv) <= BAT_BUS_STABILITY_MV
    _last_bus_mv = bus_mv
    if not (in_range and stable):
        return (None, None)  # no battery: out-of-range or floating bus
    try:
        return battery_status_from(read)
    except (OSError, ValueError):
        return (None, None)  # bus/device error: hide the indicator


def get_battery_status():
    if _tab5:
        return _tab5_battery_status()
    if esp32:
        return _esp32_battery_status()
    # simulator or no i2c
    if i2c is None:
        return None, None
    try:
        # check if battery monitor exists
        if 112 not in i2c.scan():
            return None, None
        voltage = int.from_bytes(i2c.mem_read(2, 112, 8),'little')*2.44e-3
        level = 0
        for i, (v, lvl) in enumerate(BATTERY_TABLE):
            if voltage > v:
                # max voltage
                if i == 0:
                    level = lvl
                    break
                # linear interpolation
                prevV, prevLvl = BATTERY_TABLE[i-1]
                level = int(lvl + (prevLvl-lvl)*(voltage-v)/(prevV-v))
                break
        charging = (int.from_bytes(i2c.mem_read(2, 112, 6),'little') < 8192)
        return level, charging
    except Exception as e:
        print(e)
        return None, None


# Configure the Tab5 IO expander at import time -- the standalone port ran
# pi4ioe2_init at import in platform_tab5.py, same timing here. The tab5board
# module owns the I2C0 bus (auto-initialized on first access, shared with the
# BSP display init), so the _tab5 seam is the availability probe: the unix
# harness and non-Tab5 boards never reach this. The final OUT_SET write drives
# P0 (WLAN_PWR_EN) low -- that P0-low IS the boot-time radio cut.
# tab5board.radio_off() re-asserts P0 with a read-back confirmation, mirroring
# the standalone port's main.py calling wlan.disable() at boot for latch
# certainty (this port has no wlan module; the BSP C function is its direct
# equivalent). A bus error must not prevent the app from starting.
if _tab5:
    try:
        pi4ioe2_init(tab5board.i2c_write, tab5board.i2c_read)
    except OSError as e:
        print("pi4ioe2: init failed: %s" % e)
    try:
        tab5board.radio_off()
    except OSError as e:
        print("pi4ioe2: radio cut failed: %s" % e)
