"""Which interfaces this build ships.

This is the only file that differs between the "one draft", "both drafts" and
"plain" branches: (id, name shown to the user, module). A module of None is the
classic interface that lives in gui/ and specter.py.

This build compares the two drafts. The classic interface is not on the list,
the device only falls back to it when a draft can't be started.
"""

VARIANTS = (
    ("marco", "Marco (k9ert)", "ui_marco"),
    ("schnuartz", "Schnuartz", "ui_schnuartz"),
)
