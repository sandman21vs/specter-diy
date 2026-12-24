"""Interface draft by Schnuartz, running on the Specter firmware.

Widgets, screens and navigation come from
https://github.com/Schnuartz/specter-playground (scenarios/MockUI), commit
8b410c24c015469a1fcff445cbcf986c611bae77, MIT license, see LICENSE.

What was added or replaced for the firmware:
- state/       real keys, wallets and SD card files instead of stubs/
- firmware.py  connects the screens to the firmware, see ui/bridge
- assets*.py   languages and themes, frozen instead of on the flash
Screens that the navigation of the draft does not reach were left out.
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
