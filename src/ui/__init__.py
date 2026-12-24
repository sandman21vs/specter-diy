"""Interface selector.

The firmware (keystore, hosts, apps, signing) is the same for every interface.
An interface module only provides two factories, gui_class(base) and
specter_class(base), that main.py uses instead of the stock classes.

The choice is stored in a small plain file, because it is needed before the PIN
is entered. It holds nothing sensitive: the name of the interface to start.
"""
import os
import sys

import platform
from .variants import VARIANTS

_CHOICE_FILE = "/flash/ui_variant"
_TRIAL_FILE = "/flash/ui_trial"

# None is the classic interface
_module = None
_active = None
# set when the selected interface could not be started
failure = None


def experimental():
    """True when this build ships any of the draft interfaces"""
    return any(module is not None for _, _, module in VARIANTS)


def selectable():
    """True when there is something to choose from"""
    return len(VARIANTS) > 1


def _read(path):
    try:
        with open(platform.fpath(path)) as f:
            return f.read().strip()
    except OSError:
        return None


def _write(path, value):
    with open(platform.fpath(path), "w") as f:
        f.write(value)
    platform.sync()


def _remove(path):
    if platform.file_exists(platform.fpath(path)):
        os.remove(platform.fpath(path))
        platform.sync()


def _find(name):
    for variant in VARIANTS:
        if variant[0] == name:
            return variant
    return None


def chosen():
    """Id of the interface that starts on the next boot"""
    variant = _find(_read(_CHOICE_FILE)) or VARIANTS[0]
    return variant[0]


def choose(name):
    if _find(name) is None:
        raise ValueError("Unknown interface: %s" % name)
    _write(_CHOICE_FILE, name)


def active():
    """Id of the running interface"""
    return _active


def label(name):
    variant = _find(name)
    return variant[1] if variant else "V1 (classic)"


def default_network():
    """Builds with draft interfaces are for testing: do not start on mainnet"""
    return "test" if experimental() else "main"


def load():
    """
    Loads the selected interface, to be called before anything imports the
    screens. If it fails, or if it hung before showing anything on the previous
    boot, the device starts with the classic interface instead.
    """
    global _module, _active, failure
    _module, _active, failure = None, "v1", None
    if not experimental():
        return
    name, _, modname = _find(chosen())
    if modname is None:
        return
    if _read(_TRIAL_FILE) == name:
        failure = "%s did not finish starting last time." % label(name)
        # one classic boot, then it can be tried again
        _remove(_TRIAL_FILE)
        return
    try:
        _write(_TRIAL_FILE, name)
        module = __import__(modname)
        module.install()
        _module, _active = module, name
    except Exception as e:
        sys.print_exception(e)
        failure = "%s could not be started:\n\n%r" % (label(name), e)
        _remove(_TRIAL_FILE)


def started():
    """Called when the first screen is up: the selected interface works"""
    if _module is not None:
        _remove(_TRIAL_FILE)


def gui_class(base):
    return base if _module is None else _module.gui_class(base)


def specter_class(base):
    return base if _module is None else _module.specter_class(base)


async def boot_notice(gui):
    """Tells the user this build is a test version, once per boot"""
    if experimental():
        await gui.alert(
            "Test version",
            "\n\nThis firmware is for trying out new interfaces.\n\n"
            "Use it on testnet only. Never load a recovery phrase that "
            "holds real funds.\n\n"
            "Interface: %s" % label(_active),
            button_text="I understand",
        )
    if failure is not None:
        await gui.alert(
            "Interface problem", "\n\n%s\n\nUsing the classic interface." % failure
        )


async def menu(gui, reboot):
    """Lets the user pick the interface. Takes effect after a reboot."""
    buttons = [(None, "Interface to use")]
    for name, title, _ in VARIANTS:
        # the running one is there, but there is nothing to switch
        buttons.append((name, title, name != _active))
    choice = await gui.menu(
        buttons,
        title="Interface",
        note="Now using: %s" % label(_active),
        last=(255, None),
    )
    if choice == 255:
        return
    if not await gui.prompt(
        "Switch interface?",
        "\n\nThe device will restart with\n\n%s\n\n"
        "Keys that are not saved will have to be entered again." % label(choice),
    ):
        return
    choose(choice)
    reboot()
