"""Which interfaces this build ships.

This is the only file that differs between the "one draft", "both drafts" and
"plain" branches: (id, name shown to the user, module). A module of None is the
classic interface that lives in gui/ and specter.py.

This build has all of them, to compare on one device. The first one is used
until another is chosen in the settings.
"""

VARIANTS = (
    ("v1", "V1 (classic)", None),
    ("marco", "Marco (k9ert)", "ui_marco"),
    ("schnuartz", "Schnuartz", "ui_schnuartz"),
)
