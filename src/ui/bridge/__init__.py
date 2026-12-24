"""Glue between the firmware and a draft interface.

A draft brings its own widgets, navigation and state objects. The bridge keeps
all of that and connects it to the real thing:

- gui.py      the draft becomes the home screen of the regular async GUI
- specter.py  what the draft asks for is run with the existing firmware code
- live.py     seeds and wallets shown by the draft mirror the real ones
- skin.py     firmware screens take the look of the draft

Nothing here signs, derives or stores keys on its own.
"""
