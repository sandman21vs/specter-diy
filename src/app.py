"""Base app that Specter can run"""
from errors import BaseError
from platform import maybe_mkdir, delete_recursively


def _is_printable_ascii(word):
    # MicroPython bytes have no isprintable(); a command word is plain
    # printable ASCII, while binary payloads (e.g. a raw PSBT) contain
    # high or control bytes.
    for c in word:
        if c < 0x21 or c > 0x7E:
            return False
    return True


class BaseApp:
    # set text of a button here and a callback if you want to have
    # a GUI-triggered events - it will create a menu button
    # on the main screen
    button = None
    # prefixes for commands that this app recognizes
    # should be byte sequences, no spaces i.e. b"appcommand"
    prefixes = []
    # button = ("My App menu item", callback name)

    # temp storage for command processing:
    TEMPDIR = None
    # global settings injected by the Specter class
    GLOBAL = {}

    def __init__(self, path: str):
        """path is the folder where this app should store data"""
        maybe_mkdir(path)
        self.path = path
        self.communicate = None

    def can_process(self, stream):
        """Checks if the app can process this stream"""
        prefix = self.get_prefix(stream)
        return prefix in self.prefixes

    def get_prefix(self, stream):
        """Gets prefix from the stream (first "word")"""
        prefix = stream.read(20)
        if b" " not in prefix:
            if len(prefix) < 20:
                return prefix
            stream.seek(0)
            return None
        word = prefix.split(b" ")[0]
        # Binary payloads (e.g. a raw PSBT) may contain 0x20 bytes inside
        # their first 20 bytes; only a printable-ASCII word is a command.
        if not word or not _is_printable_ascii(word):
            stream.seek(0)
            return None
        # point to the beginning of the data
        stream.seek(len(word) + 1)
        return word

    def init(self, keystore, network, show_loader, communicate):
        """
        This method is called when new key is loaded
        or a different network is selected.
        `show_loader` is a function that is used to display a loader while processing data
        `communicate` is an async function that allows cross-app communication with another apps.
        Pass a readable stream to `communicate` function to simulate host command processing.
        Optionally you can pass a name of the app to communicate with
        by calling i.e. `await self.communicate(stream, app="wallets")`
        """
        self.keystore = keystore
        self.network = network
        self.show_loader = show_loader
        self.communicate = communicate

    def wipe(self):
        """
        Delete all the contents of the app
        including the app folder itself.
        """
        delete_recursively(self.path, include_self=True)

    @property
    def tempdir(self):
        if self.TEMPDIR is None:
            return None
        maybe_mkdir(self.TEMPDIR)
        path = self.TEMPDIR+"/"+type(self).__name__
        maybe_mkdir(path)
        return path


class AppError(BaseError):
    NAME = "Application error"
