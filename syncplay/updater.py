# Part of SyncBloom, GPL-3.0. Looks for a new version of SyncBloom, downloads it and installs it.
#
# There is no window in here, that is UpdateNote in ui/look.py. Everything here can be slow, so it runs in its own thread.
import collections
import hashlib
import http.client
import json
import os
import re
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request

from syncplay import syncbloom_version
from syncplay.utils import getFlatpakName, isWindows

API = "https://api.github.com/repos/RobinMiljoen/SyncBloom-Syncplay/releases/latest"
DOWNLOADS = "https://github.com/RobinMiljoen/SyncBloom-Syncplay/releases/download"
PAGE = "https://github.com/RobinMiljoen/SyncBloom-Syncplay/releases/latest"
FLATPAK_VERSION = "https://robinmiljoen.github.io/SyncBloom-Syncplay/version.txt"  # Flatpak gets new versions from this page
FLATPAK_ORIGIN = "https://robinmiljoen.github.io"  # Only asked by the Flatpak
# Nothing else is ever asked, also not when GitHub sends us on. The last two are where GitHub keeps the files
ORIGINS = ("https://api.github.com", "https://github.com", "https://release-assets.githubusercontent.com", "https://objects.githubusercontent.com")
TIMEOUT = 15  # Seconds without any answer
MAX_ANSWER, MAX_ANSWER_TIME = 2000000, 30  # Bytes and seconds
MAX_SIZE, MAX_TIME = 400000000, 3600  # The same for the new version itself
PREFIX = ".syncbloom-update-"
CLOSING = "SyncBloom-is-closing"  # The same name is in packaging/installer.iss

Release = collections.namedtuple("Release", "version file size digest")


class UpdateError(Exception):
    """The update did not happen. The name is that of the text for the person, in messages_en.py."""

    def __init__(self, name, reason=""):
        super(UpdateError, self).__init__("{} {}".format(name, reason))
        self.name = name
        self.again = name == "new-version-broken-error"  # Trying again can help


def checkOrigin(url):
    parts = urllib.parse.urlsplit(url)
    if "{}://{}".format(parts.scheme, parts.netloc) not in ORIGINS + ((FLATPAK_ORIGIN,) if getFlatpakName() else ()):
        raise OSError("SyncBloom does not get updates from {}".format(parts.netloc))


class OnlyOurOrigins(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, file, code, message, headers, url):
        checkOrigin(url)
        return super(OnlyOurOrigins, self).redirect_request(request, file, code, message, headers, url)


def getCertificates():
    """Those of the computer, and certifi's: our Linux download can't find the first on every Linux."""
    context = ssl.create_default_context()
    try:
        import certifi
    except ImportError:
        return context  # Run from the source folder, then the computer's own are there
    context.load_verify_locations(certifi.where())
    return context


def read(url, limit, seconds, write):
    """Hand everything at this address to write, piece by piece, but never more than the limit."""
    checkOrigin(url)
    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=getCertificates()), OnlyOurOrigins())
    count, end = 0, time.monotonic() + seconds
    with opener.open(urllib.request.Request(url, headers={"User-Agent": "SyncBloom"}), timeout=TIMEOUT) as answer:
        while True:
            piece = answer.read1(65536)
            if not piece:
                return
            count += len(piece)
            if count > limit:
                raise ValueError("More than {} bytes from {}".format(limit, url))
            if time.monotonic() > end:
                raise TimeoutError("It takes too long")
            write(piece)


def getNumbers(version):
    """0.10 is newer than 0.9, and 0.5.0 is the same as 0.5."""
    numbers = [int(number) for number in version.split(".")]
    while numbers and numbers[-1] == 0:
        numbers.pop()
    return numbers


def getOwnFile():
    """The file that an update replaces: the AppImage, or the installed SyncBloom.exe. None if there is nothing we may replace."""
    if not getattr(sys, "frozen", ""):
        return None
    program = os.path.realpath(sys.executable)
    if isWindows():
        return program if os.path.isfile(os.path.join(os.path.dirname(program), "unins000.exe")) else None
    image, folder = os.environ.get("APPIMAGE"), os.environ.get("APPDIR")
    # Someone can start us from another AppImage, a terminal for example. Then these two are about that one
    if image and folder and program.startswith(os.path.realpath(folder) + os.sep) and os.path.isfile(image):
        return os.path.realpath(image)
    return None


def getDownloadFolder(own):
    return tempfile.gettempdir() if isWindows() else os.path.dirname(own)  # Next to the AppImage, so it can take its place in one go


def removeLeftovers():
    """Downloads that were broken off by closing SyncBloom, and on Windows the installer of the last update."""
    own = getOwnFile()
    if own is None:
        return
    with os.scandir(getDownloadFolder(own)) as files:
        for file in files:
            if file.name.startswith(PREFIX) and file.is_file(follow_symlinks=False) and time.time() - file.stat().st_mtime > 3600:
                os.remove(file.path)


def canInstall():
    return bool(getFlatpakName() or getOwnFile())


def getNewestFlatpak():
    data = bytearray()
    read(FLATPAK_VERSION, 100, MAX_ANSWER_TIME, data.extend)
    version = data.decode("utf-8").strip()
    if not re.fullmatch(r"[0-9]{1,6}(\.[0-9]{1,6}){0,3}", version):
        raise ValueError("Our page gave an odd answer")
    return Release(version, None, None, None) if getNumbers(version) > getNumbers(syncbloom_version) else None


def getNewest():
    """The release that is newer than this SyncBloom, or None. An error if there is no answer, or an odd one."""
    if getFlatpakName():
        return getNewestFlatpak()
    data = bytearray()
    read(API, MAX_ANSWER, MAX_ANSWER_TIME, data.extend)
    release = json.loads(data.decode("utf-8"))
    tag = release.get("tag_name") if isinstance(release, dict) else None
    if not isinstance(tag, str) or not re.fullmatch(r"v[0-9]{1,6}(\.[0-9]{1,6}){0,3}", tag):
        raise ValueError("GitHub gave an odd answer")
    if release.get("draft") or release.get("prerelease") or getNumbers(tag[1:]) <= getNumbers(syncbloom_version):
        return None
    name = "SyncBloom-Setup.exe" if isWindows() else "SyncBloom-Linux.AppImage"
    files = release.get("assets")
    for file in files if isinstance(files, list) else ():
        if isinstance(file, dict) and file.get("name") == name:
            return Release(tag[1:], name, file.get("size"), file.get("digest"))
    return Release(tag[1:], name, None, None)  # Still worth telling, but it can't be installed from here


def install(release, progress):
    """Download the new version, check it, put it in place and start it. After this, SyncBloom has to close."""
    if getFlatpakName():
        from syncplay import flatpakupdate
        try:
            flatpakupdate.install(progress)
        except flatpakupdate.FlatpakError as error:
            raise UpdateError("new-version-other-error", error) from error
        try:
            flatpakupdate.startNewVersion()
        except OSError as error:
            raise UpdateError("new-version-start-error", error) from error
        return
    own = getOwnFile()
    checkRelease(release)
    try:
        handle, path = tempfile.mkstemp(prefix=PREFIX, suffix=".exe" if isWindows() else "", dir=getDownloadFolder(own))
    except OSError as error:
        raise UpdateError("new-version-folder-error", error) from error
    try:
        with os.fdopen(handle, "wb") as file:
            download("{}/v{}/{}".format(DOWNLOADS, release.version, release.file), release, file, progress)
        if isWindows():
            startInstaller(path)
        else:
            replaceAndStart(path, own)
    except BaseException:
        if os.path.exists(path):  # Not if it already took the place of the old one
            os.remove(path)
        raise


def checkRelease(release):
    if not isinstance(release.size, int) or not 0 < release.size <= MAX_SIZE or not re.fullmatch(r"sha256:[0-9a-f]{64}", str(release.digest)):
        raise UpdateError("new-version-wrong-error", "size {}, digest {}".format(release.size, release.digest))


def download(url, release, file, progress):
    checksum, shown = hashlib.sha256(), None

    def write(piece):
        nonlocal shown
        file.write(piece)
        checksum.update(piece)
        percent = file.tell() * 100 // release.size
        if percent != shown:
            shown = percent
            progress(percent)

    try:
        read(url, release.size, MAX_TIME, write)
        file.flush()
        os.fsync(file.fileno())
    except ValueError as error:
        raise UpdateError("new-version-wrong-error", error) from error
    except (OSError, http.client.HTTPException) as error:
        raise UpdateError("new-version-broken-error", error) from error
    if file.tell() < release.size:
        raise UpdateError("new-version-broken-error", "{} of {} bytes".format(file.tell(), release.size))
    if "sha256:" + checksum.hexdigest() != release.digest:
        raise UpdateError("new-version-wrong-error", "sha256:" + checksum.hexdigest())


def getCleanEnvironment():
    """Without what PyInstaller and AppImage set for this SyncBloom, or the new one takes itself for a part of the old one."""
    return {name: value for name, value in os.environ.items()
            if not name.startswith("_PYI_") and name not in ("APPIMAGE", "APPDIR", "ARGV0", "OWD")}


def replaceAndStart(path, own):
    try:
        os.chmod(path, os.stat(own).st_mode & 0o777 | 0o100)
        os.replace(path, own)
    except OSError as error:
        raise UpdateError("new-version-folder-error", error) from error
    try:
        subprocess.Popen([own], env=getCleanEnvironment(), stdin=subprocess.DEVNULL, start_new_session=True)
    except OSError as error:
        raise UpdateError("new-version-start-error", error) from error


def startInstaller(path):
    """The installer waits until this SyncBloom is closed, and starts the new one. See packaging/installer.iss."""
    import ctypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    if not kernel.CreateMutexW(None, False, CLOSING):  # Never closed: Windows does that when we really are gone
        raise UpdateError("new-version-start-error", ctypes.WinError(ctypes.get_last_error()))
    kernel.SetDllDirectoryW(None)  # PyInstaller's advice for starting another program
    try:
        subprocess.Popen([path, "/SILENT", "/NORESTART", "/NOCANCEL", "/UPDATE=1"], env=getCleanEnvironment(), cwd=os.path.dirname(path))
    except OSError as error:
        raise UpdateError("new-version-start-error", error) from error
