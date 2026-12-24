"""Interface draft by k9ert, running on the Specter firmware.

Widgets, menus and navigation come from
https://github.com/k9ert/specter-playground (scenarios/MockUI), commit
8464139d0383e16ebff1ccb0fca665aef03c0870, MIT license, see LICENSE.

What was added or replaced for the firmware:
- state/       real keys and wallets instead of the dummies in stubs/
- firmware.py  connects the menus to the firmware, see ui/bridge
- assets*.py   languages and themes, frozen instead of on the flash
"""


def install():
    from . import firmware

    firmware.install()


def gui_class(base):
    from . import firmware

    return firmware.gui_class(base)


def specter_class(base):
    from . import firmware

    return firmware.specter_class(base)
