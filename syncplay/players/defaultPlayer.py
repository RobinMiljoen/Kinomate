# Part of SyncBloom, GPL-3.0. Which program does this person use for videos?
import configparser
import os
import shlex
import shutil
import subprocess

from syncplay.utils import isLinux, isWindows

ENDINGS = (".mkv", ".mp4")
TYPES = ("video/x-matroska", "video/mp4")


def _fromWindows(ending):
    import ctypes
    from ctypes import wintypes
    executable, noTruncate = 2, 0x20  # ASSOCSTR_EXECUTABLE, ASSOCF_NOTRUNCATE
    size = wintypes.DWORD(2048)
    path = ctypes.create_unicode_buffer(size.value)
    result = ctypes.windll.shlwapi.AssocQueryStringW(noTruncate, executable, ending, None, path, ctypes.byref(size))
    return path.value if result == 0 else None


def _findDesktopFile(name):
    folders = [os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")]
    folders += (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
    for folder in folders:
        path = os.path.join(folder, "applications", name)
        if os.path.isfile(path):
            return path
    return None


def _fromLinux(type_):
    try:
        name = subprocess.run(["xdg-mime", "query", "default", type_], capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return None  # No xdg-mime here, so there is no default to know about
    path = _findDesktopFile(name.split(";")[0]) if name else None
    if path is None:
        return None
    entry = configparser.RawConfigParser(strict=False)
    try:
        entry.read(path, encoding="utf-8")
        command = shlex.split(entry.get("Desktop Entry", "Exec"))
    except (configparser.Error, ValueError, OSError):
        return None  # A broken menu entry of another program
    return shutil.which(command[0]) if command else None  # "flatpak run ..." gives flatpak, which is not a player


def getDefaultPlayerPaths():
    """The programs that open videos on this computer, also ones that SyncBloom can't control."""
    if isWindows():
        paths = [_fromWindows(ending) for ending in ENDINGS]
    elif isLinux():
        paths = [_fromLinux(type_) for type_ in TYPES]
    else:
        paths = []
    return [path for path in paths if path]
