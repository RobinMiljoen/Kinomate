# Part of SyncBloom, GPL-3.0. Other apps can open a video in SyncBloom, with an address like syncbloom://play?link=https%3A%2F%2F...
# Every website can do that too, so nothing in here is trusted: the window decides what may play without a question.
import ctypes
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.parse

from PySide6.QtCore import QLockFile, QStandardPaths

from syncplay import constants
from syncplay.updater import getOwnFile
from syncplay.utils import getFlatpakName, isWindows
from syncplay.vendor.Qt import QtCore, QtNetwork, QtWidgets

MAX_LINK_LENGTH = 8000
MAX_MESSAGE_LENGTH = 20 * MAX_LINK_LENGTH
CONNECT_TIME = 1000  # Milliseconds
ANSWER_TIME = 8000  # SyncBloom can be busy starting
TAKE_OVER_TIME = 3000
STREMBLOOM_TIME = 1000  # It answers at once, also when its page is busy

receiver = None  # The one of this SyncBloom


class NoAnswer(Exception):
    """Another SyncBloom is open, but it does not react."""


def getLink(address):
    """The web link in our address, or an empty text if there is no good one in it."""
    try:
        parts = urllib.parse.urlsplit(address)
        links = urllib.parse.parse_qs(parts.query, errors="strict").get("link", [])
        if parts.scheme not in constants.LINK_SCHEMES or parts.netloc != "play" or len(links) != 1:
            return ""
        return links[0] if isGoodLink(links[0]) else ""
    except ValueError:
        return ""


def isGoodLink(link):
    return link.startswith(("http://", "https://")) and len(link) <= MAX_LINK_LENGTH and link.isprintable() and " " not in link


def getMeetingPlace(iniPath):
    """Where SyncBloom listens. Every settings file has its own, so a test never ends up in the real one."""
    name = "syncbloom-" + hashlib.sha256(os.path.realpath(iniPath).encode("utf-8", "surrogateescape")).hexdigest()[:16]
    if isWindows():
        return name
    # A Flatpak that is started twice only shares this one folder with itself
    folder = ("app", getFlatpakName()) if getFlatpakName() else ()
    return os.path.join(QStandardPaths.writableLocation(QStandardPaths.RuntimeLocation), *folder, name)


def sendToOpenSyncBloom(place, link, token):
    """False if no SyncBloom is open."""
    connection = QtNetwork.QLocalSocket()
    connection.connectToServer(place)
    if not connection.waitForConnected(CONNECT_TIME):
        return False
    if isWindows():
        ctypes.windll.user32.AllowSetForegroundWindow(-1)  # Or Windows does not let the open one come to the front
    connection.write(json.dumps({"link": link, "token": token}).encode("utf-8") + b"\n")
    if not connection.waitForReadyRead(ANSWER_TIME) or bytes(connection.readAll()) != b"ok\n":
        raise NoAnswer()
    return True


def askStremBloom(place, link, parent, answer):
    """answer(True) if StremBloom says that someone just clicked this video there. Websites can't reach the place where it listens."""
    if isWindows():  # Another user of the PC can open that pipe first, and would say yes to everything
        answer(False)
        return
    connection = QtNetwork.QLocalSocket(parent)
    waiting = [answer]

    def done(isClicked):
        if waiting:
            connection.deleteLater()
            waiting.pop()(isClicked)

    def read():
        if connection.canReadLine():
            done(bytes(connection.readLine()) == b"yes\n")

    connection.connected.connect(lambda: connection.write(json.dumps({"opened": link}).encode("utf-8") + b"\n"))
    connection.readyRead.connect(read)
    connection.errorOccurred.connect(lambda error: done(False))  # Not open, or an older one that does not know the question
    QtCore.QTimer.singleShot(STREMBLOOM_TIME, connection, lambda: done(False))
    connection.connectToServer(place)


def bringToFront(token):
    if token:
        os.environ["XDG_ACTIVATION_TOKEN"] = token  # Wayland only lets a window come to the front with this, Qt uses it once
    for window in QtWidgets.QApplication.topLevelWidgets():
        if window.isVisible() and window.isWindow() and not window.parent():
            window.setWindowState(window.windowState() & ~QtCore.Qt.WindowMinimized)
            window.raise_()
            window.activateWindow()


class LinkReceiver(QtCore.QObject):
    """Takes links from a second SyncBloom that was started with one, and keeps the last until the window can use it."""

    def __init__(self, place):
        super().__init__()
        self._place = place
        self._handler = None
        self._waiting = None
        self._server = QtNetwork.QLocalServer(self)
        self._server.setSocketOptions(QtNetwork.QLocalServer.UserAccessOption)
        self._server.newConnection.connect(self._welcome)
        self._lock = QLockFile(place + ".lock" if os.path.isabs(place) else os.path.join(QtCore.QDir.tempPath(), place + ".lock"))
        self._lock.setStaleLockTime(0)  # Only the lock of a SyncBloom that is gone does not count
        self._takeOver = QtCore.QTimer(self)
        self._takeOver.setInterval(TAKE_OVER_TIME)
        self._takeOver.timeout.connect(self.listen)

    def listen(self):
        """False if another SyncBloom already does. Then we take over when that one closes."""
        if not self._lock.tryLock(0):
            self._takeOver.start()
            return False
        self._takeOver.stop()
        QtNetwork.QLocalServer.removeServer(self._place)  # Left behind by one that crashed
        if not self._server.listen(self._place):
            self._lock.unlock()
            raise OSError(self._server.errorString())
        return True

    def close(self):
        self._handler = None
        self._takeOver.stop()
        if self._server.isListening():
            self._server.close()
            self._lock.unlock()

    def setHandler(self, handler):
        """handler(link). The link is empty if it was not a good one."""
        self._handler = handler
        if self._waiting is not None:
            waiting, self._waiting = self._waiting, None
            handler(waiting)

    def receive(self, link):
        if self._handler:
            self._handler(link)
        elif link or self._waiting is None:  # A wrong link does not take the place of a good one
            self._waiting = link

    def _welcome(self):
        while self._server.hasPendingConnections():
            connection = self._server.nextPendingConnection()
            connection.disconnected.connect(connection.deleteLater)
            connection.readyRead.connect(lambda connection=connection: self._read(connection))
            QtCore.QTimer.singleShot(ANSWER_TIME, connection, connection.abort)

    def _read(self, connection):
        if connection.bytesAvailable() > MAX_MESSAGE_LENGTH:
            connection.abort()
            return
        if not connection.canReadLine():
            return
        try:
            message = json.loads(bytes(connection.readLine()).decode("utf-8"))
            link, token = message["link"], message["token"]
            if not isinstance(link, str) or not isinstance(token, str):
                raise TypeError()
        except (ValueError, KeyError, TypeError):
            connection.abort()
            return
        connection.write(b"ok\n")
        connection.flush()
        connection.disconnectFromServer()
        bringToFront(token)
        self.receive(link if isGoodLink(link) else "")


def start(iniPath, address, token):
    """Gives the link in our address to the SyncBloom that is open: True, and we can stop. Otherwise it is for us."""
    global receiver
    place = getMeetingPlace(iniPath)
    link = None if address is None else getLink(address)
    if link is not None and sendToOpenSyncBloom(place, link, token):
        return True
    receiver = LinkReceiver(place)
    if not receiver.listen() and link is not None:
        for _ in range(20):  # Two links at the same moment: the other one was just faster, but may not listen yet
            time.sleep(0.1)
            if sendToOpenSyncBloom(place, link, token):
                receiver.close()
                return True
    if link is not None:
        receiver.receive(link)
    return False


def registerAppImage():
    """An AppImage installs nothing, so it has to tell the computer itself that our addresses are for SyncBloom."""
    image = None if isWindows() else getOwnFile()
    if not image:
        return
    folder = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "applications")
    kind = "".join("x-scheme-handler/{};".format(scheme) for scheme in constants.LINK_SCHEMES)
    installed = os.path.join(folder, "syncbloom.desktop")  # Made by scripts/install.sh
    if os.path.isfile(installed):
        with open(installed, encoding="utf-8") as file:
            if kind in file.read():
                return
    path = image
    for sign in '\\"`$':
        path = path.replace(sign, "\\" + sign)
    path = path.replace("\\", "\\\\").replace("%", "%%")
    oldLink = os.path.join(folder, "kinomate-link.desktop")  # Our old name. Or there are two apps for the same links
    if os.path.isfile(oldLink):
        os.remove(oldLink)
    text = '[Desktop Entry]\nType=Application\nName=SyncBloom\nExec="{}" %u\nNoDisplay=true\nMimeType={}\n'.format(path, kind)
    own = os.path.join(folder, "syncbloom-link.desktop")
    if os.path.isfile(own):
        with open(own, encoding="utf-8") as file:
            if file.read() == text:
                return
    os.makedirs(folder, exist_ok=True)
    with open(own + ".new", "w", encoding="utf-8") as file:
        file.write(text)
    os.replace(own + ".new", own)
    tool = shutil.which("update-desktop-database")
    if tool:
        subprocess.run([tool, folder], timeout=10, check=True)
