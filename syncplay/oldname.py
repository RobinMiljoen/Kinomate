# Part of SyncBloom, GPL-3.0. Until version 0.7 SyncBloom was called Kinomate. Everything for people who come from that is here.
import os
import shutil
import sys
import traceback

from syncplay import constants
from syncplay.utils import isWindows

OLD_CONFIG_NAME = "kinomate.ini"
WINDOW_SETTINGS = ("Interface", "MainWindow", "MediaBrowseDialog", "MoreSettings", "PlayerList")


def takeOverSettings(folders):
    """The first time: copy what Kinomate saved. Kinomate keeps its own, for who goes back. Never writes over anything of SyncBloom."""
    for folder in folders:
        old, new = os.path.join(folder, OLD_CONFIG_NAME), os.path.join(folder, constants.DEFAULT_CONFIG_NAME)
        if os.path.exists(new) or not os.path.isfile(old):
            continue
        try:
            copyWindowSettings()
            takeOverPrograms()
            shutil.copy2(old, new + ".new")
            os.replace(new + ".new", new)  # Last, so if something above fails it all happens again next time
        except OSError:  # SyncBloom works without the old settings too, so it still has to start
            traceback.print_exc(file=sys.stderr)


def copyWindowSettings():
    try:
        from PySide6.QtCore import QSettings
    except ImportError:
        return  # Without a window there is nothing to copy
    for name in WINDOW_SETTINGS:
        old, new = QSettings("Kinomate", name), QSettings("SyncBloom", name)
        if new.allKeys():
            continue
        for key in old.allKeys():
            new.setValue(key, old.value(key))
        new.sync()
        if new.status() != QSettings.Status.NoError:
            raise OSError("The window settings of Kinomate could not be copied: {}".format(name))


def takeOverPrograms():
    """yt-dlp, if someone let Kinomate get it. This one does move: it is big, and SyncBloom updates it."""
    from syncplay import videoprogram
    new = videoprogram.getFolder()
    old = os.path.join(os.path.dirname(os.path.dirname(new)), "Kinomate" if isWindows() else "kinomate", "programs")
    if os.path.isdir(old) and not os.path.exists(new):
        os.makedirs(os.path.dirname(new), exist_ok=True)
        os.replace(old, new)
