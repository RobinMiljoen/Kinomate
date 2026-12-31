# Part of SyncBloom, GPL-3.0. Gets yt-dlp, the program that finds the video in a page of YouTube, and keeps it up to date.
#
# It is only for SyncBloom: it goes in a folder of our own, and nothing else on the computer changes. mpv starts it by itself.
# If someone has their own yt-dlp, that one is used. The window for this is VideoProgramNote in ui/look.py.
# Everything here except the first three can be slow, so it runs in its own thread.
import json
import os
import platform
import re
import subprocess
import tempfile
import time

from syncplay import updater
from syncplay.utils import isWindows

API = "https://api.github.com/repos/yt-dlp/yt-dlp/releases/latest"
DOWNLOADS = "https://github.com/yt-dlp/yt-dlp/releases/download"
FILES = {"windows": "yt-dlp.exe", "linux": "yt-dlp_linux"}  # Both work without Python
MAX_START_TIME = 60  # Seconds. It unpacks itself every time, and Windows may look at a new program first


def getFolder():
    if isWindows():
        return os.path.join(os.environ["LOCALAPPDATA"], "SyncBloom", "programs")  # Also in packaging/installer.iss
    data = os.environ.get("XDG_DATA_HOME", "")
    return os.path.join(data if os.path.isabs(data) else os.path.expanduser("~/.local/share"), "syncbloom", "programs")


def getFile():
    return os.path.join(getFolder(), "yt-dlp.exe" if isWindows() else "yt-dlp")


def letPlayerFindIt():
    """At the end, so that someone's own yt-dlp goes first. Also when it is not there yet."""
    folder, folders = getFolder(), os.environ.get("PATH", os.defpath).split(os.pathsep)
    if folder not in folders:
        os.environ["PATH"] = os.pathsep.join(folders + [folder])


def isPossible():
    """The makers have a file for this kind of computer."""
    return platform.system().lower() in FILES and platform.machine().lower() in ("x86_64", "amd64")


def getNewest():
    data = bytearray()
    updater.read(API, updater.MAX_ANSWER, updater.MAX_ANSWER_TIME, data.extend)
    release = json.loads(data.decode("utf-8"))
    tag = release.get("tag_name") if isinstance(release, dict) else None
    if not isinstance(tag, str) or not re.fullmatch(r"[0-9]{4}(\.[0-9]{1,6}){2,3}", tag):
        raise ValueError("GitHub gave an odd answer about yt-dlp")
    name, files = FILES[platform.system().lower()], release.get("assets")
    for file in files if isinstance(files, list) else ():
        if isinstance(file, dict) and file.get("name") == name:
            return updater.Release(tag, name, file.get("size"), file.get("digest"))
    raise ValueError("There is no {} in yt-dlp {}".format(name, tag))


def getVersion(path):
    """This starts it, so it also shows whether it works on this computer."""
    options = {"creationflags": subprocess.CREATE_NO_WINDOW} if isWindows() else {}
    answer = subprocess.run([path, "--ignore-config", "--version"], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=MAX_START_TIME,
                            env=updater.getCleanEnvironment(), check=True, **options)
    return answer.stdout.strip()


def install(progress):
    """Download the newest one, check it, try it and only then put it in place."""
    release = getNewest()
    updater.checkRelease(release)
    folder = getFolder()
    os.makedirs(folder, exist_ok=True)
    handle, path = tempfile.mkstemp(prefix=updater.PREFIX, suffix=".exe" if isWindows() else "", dir=folder)
    try:
        with os.fdopen(handle, "wb") as file:
            updater.download("{}/{}/{}".format(DOWNLOADS, release.version, release.file), release, file, progress)
        os.chmod(path, 0o755)
        version = getVersion(path)
        if version != release.version:
            raise ValueError("yt-dlp says it is {}, not {}".format(version, release.version))
        os.replace(path, getFile())
    except BaseException:
        if os.path.exists(path):
            os.remove(path)
        raise


def update():
    """YouTube changes often, and then an old yt-dlp stops working. Only for the one that we put there."""
    if not os.path.isfile(getFile()):
        return
    with os.scandir(getFolder()) as files:  # Downloads that were broken off by closing SyncBloom
        for file in files:
            if file.name.startswith(updater.PREFIX) and time.time() - file.stat().st_mtime > 3600:
                os.remove(file.path)
    try:
        numbers = updater.getNumbers(getVersion(getFile()))
    except (OSError, ValueError, subprocess.SubprocessError):
        numbers = []  # It does not work, so any other is better
    if updater.getNumbers(getNewest().version) > numbers:
        install(lambda percent: None)
