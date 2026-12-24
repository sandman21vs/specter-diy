"""Which interfaces this build ships.

This is the only file that differs between the "one draft", "both drafts" and
"plain" branches: (id, name shown to the user, module). A module of None is the
classic interface that lives in gui/ and specter.py.
"""

VARIANTS = (
    ("v1", "V1 (classic)", None),
    ("schnuartz", "Schnuartz", "ui_schnuartz"),
)
