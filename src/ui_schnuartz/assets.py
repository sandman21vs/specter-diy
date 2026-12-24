"""Read-only files of the interface, frozen with the firmware.

Added for Specter: the draft keeps these on the flash file system.
"""
from io import BytesIO
import json

import platform
from .assets_data import FILES


def _name(path):
    # the file managers use /flash/<folder>/<file>
    return path[7:] if path.startswith("/flash/") else path


def exists(path):
    return _name(path) in FILES


def listdir(folder):
    prefix = _name(folder).rstrip("/") + "/"
    return [name[len(prefix):] for name in FILES if name.startswith(prefix)]


def open_file(path):
    name = _name(path)
    if name not in FILES:
        raise OSError(2)
    return BytesIO(FILES[name])


def _settings_path(path):
    # one directory per interface, both drafts use the same names
    return platform.fpath("/flash/ui_schnuartz_%s" % _name(path).replace("/", "_"))


def load_settings(path):
    """Preferences of the interface (theme, language), not sensitive"""
    with open(_settings_path(path)) as f:
        return json.load(f)


def save_settings(path, value):
    with open(_settings_path(path), "w") as f:
        json.dump(value, f)
