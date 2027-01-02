# Part of SyncBloom, GPL-3.0. Tells Stremio what is watched here: started, how far, and finished. Stremio does the rest: the next
# episode, your account, and trackers such as AniList. That needs StremBloom, which also puts the episode in the link.
import json
import os
import re
import sys
import time
import traceback
import urllib.parse
import uuid

from PySide6.QtCore import QStandardPaths

from syncplay import videoprogram
from syncplay.messages import getMessage
from syncplay.utils import isWindows
from syncplay.vendor.Qt import QtCore, QtNetwork

TICK = 1000  # Milliseconds
TELL_EVERY = 180  # Seconds. Stremio itself saves this often too
LEAST_PLAYED = 5  # Seconds. Then it really started, and it counts like in Stremio itself
FINISHED_AT = 0.9  # Of the video. Stremio goes to the next episode here too
FINISHED_PLAYED = (300, 0.2)  # Seconds, or this part of the video: skipping to the end is not watching
LONGEST_STEP = 5  # Seconds between two looks. More is a jump
ANSWER_TIME = 100000  # Milliseconds. StremBloom answers within 90 seconds
RETRY, LONGEST_RETRY = 60, 3600  # Seconds. The first one also for a start that Stremio did not hear
KEEP = 7 * 24 * 3600  # Seconds that a finished video waits for StremBloom
CLOSE_TIME = 500  # Milliseconds


def getPlace():
    """Where StremBloom listens (watched.rs there)."""
    if isWindows():
        return "io.github.robinmiljoen.strembloom.{}.watched".format(os.environ.get("USERNAME", ""))
    return os.path.join(QStandardPaths.writableLocation(QStandardPaths.RuntimeLocation), "app", "io.github.robinmiljoen.StremGlow", "watched")


def getVideo(link):
    """What StremBloom wrote in a Stremio link: the kind, the film or series, and the video. None if it is not there."""
    marks = urllib.parse.parse_qs(urllib.parse.urlsplit(link).query).get("stremio", [])
    parts = [urllib.parse.unquote(part) for part in marks[0].split("/")] if len(marks) == 1 else []
    if len(parts) != 3 or not all(re.fullmatch(r"[A-Za-z0-9:._-]{1,200}", part) for part in parts):
        return None
    return parts


class Waiting:
    """Finished videos that Stremio does not know yet. In a file, for when StremBloom or SyncBloom is closed."""

    def __init__(self, mayStore):
        self._path = os.path.join(os.path.dirname(videoprogram.getFolder()), "watched.json")
        self._mayStore = mayStore
        self._reports = self._read()

    def _read(self):
        if not self._mayStore or not os.path.isfile(self._path):
            return []
        try:
            with open(self._path, encoding="utf-8") as file:
                return json.load(file)
        except ValueError:  # Someone changed the file. SyncBloom still has to start, and the file is kept
            traceback.print_exc(file=sys.stderr)
            os.replace(self._path, self._path + ".broken")
            return []

    def _change(self, change):
        # Another SyncBloom can use the same file, so look again first
        if self._mayStore and os.path.isfile(self._path):
            known = {report["id"] for report in self._reports}
            self._reports += [report for report in self._read() if report["id"] not in known]
        change()
        if self._mayStore and os.path.isfile(self._path):
            self._write()

    def _write(self):
        with open(self._path + ".new", "w", encoding="utf-8") as file:
            json.dump(self._reports, file)
        os.replace(self._path + ".new", self._path)

    def remember(self):
        """StremBloom is on this PC. For who does not have it, nothing is written down."""
        if self._mayStore and not os.path.isfile(self._path):
            os.makedirs(os.path.dirname(self._path), exist_ok=True)
            self._write()

    def add(self, report):
        self._change(lambda: self._reports.append({**report, "since": time.time()}))

    def remove(self, id_):
        def change():
            self._reports = [report for report in self._reports if report["id"] != id_]
        self._change(change)

    def getAll(self):
        old = [report["id"] for report in self._reports if time.time() - report["since"] > KEEP]
        for id_ in old:
            self.remove(id_)
        return [{key: value for key, value in report.items() if key != "since"} for report in self._reports]


class Watched(QtCore.QObject):
    def __init__(self, client):
        super().__init__()
        self._client = client
        self._waiting = Waiting(not client._config["noStore"])
        self._asked = {}  # Reports that are on their way, with their connection
        self._retryAt = {}
        self._retryTime = {}
        self._forget()
        self._timer = QtCore.QTimer(self)
        self._timer.timeout.connect(self._look)
        self._timer.start(TICK)

    def _forget(self):
        self._link = self._video = self._position = None
        self._duration = self._played = self._told = 0
        self._isFinished = self._isKnown = False  # Known: Stremio heard that this one started
        self._toldAt = None

    def isOn(self):
        return self._client._config["tellStremio"]

    def _look(self):
        file = self._client.userlist.currentUser.file if self._client._player else None
        link = (file or {}).get("path")
        if link != self._link:
            self._tellPlace()
            self._forget()
            self._link = link
            self._video = getVideo(link) if link and self._client.isStremioLink(link) else None
        if self._video and self.isOn():
            self._follow(file["duration"] or 0)
        self._retry()

    def _follow(self, duration):
        # When a video breaks off, Syncplay makes its duration shorter. That is not the end.
        self._duration = max(self._duration, duration)
        before, self._position = self._position, self._client.getStoredPlayerPosition()
        if self._position is None or before is None or not 0 < self._position - before <= LONGEST_STEP:
            return
        self._played += self._position - before
        if self._isFinished or not self._duration:
            return
        if self._position >= self._duration * FINISHED_AT and self._played >= min(FINISHED_PLAYED[0], self._duration * FINISHED_PLAYED[1]):
            self._isFinished = True
            report = self._makeReport(True)
            self._waiting.add(report)
            self._send(report)
        elif self._isTimeToTell():
            self._tellPlace()

    def _isTimeToTell(self):
        if self._asked:  # StremBloom is still busy with the last one
            return False
        return self._toldAt is None or time.monotonic() - self._toldAt >= (TELL_EVERY if self._isKnown else RETRY)

    def _makeReport(self, isFinished):
        kind, meta, video = self._video
        played, self._told, self._toldAt = self._played - self._told, self._played, time.monotonic()
        return {"id": uuid.uuid4().hex, "type": kind, "meta": meta, "video": video, "link": self._link, "time": max(0, self._position) * 1000,
                "duration": self._duration * 1000, "played": played * 1000, "finished": isFinished}

    def _getPlace(self):
        """How far it is, if Stremio does not know that yet. Not kept for later: then Stremio can be further already."""
        if not self._video or not self.isOn() or self._isFinished or not self._duration or self._position is None:
            return None
        if self._played < LEAST_PLAYED or self._played == self._told:
            return None
        return self._makeReport(False)

    def _tellPlace(self):
        report = self._getPlace()
        if report:
            self._send(report)

    def _send(self, report):
        id_ = report["id"]
        connection = QtNetwork.QLocalSocket(self)
        self._asked[id_] = connection
        connection.connected.connect(lambda: connection.write(json.dumps(report).encode("utf-8") + b"\n"))
        connection.readyRead.connect(lambda: connection.canReadLine() and self._answered(report, bytes(connection.readLine()).decode("utf-8", "replace").strip()))
        connection.errorOccurred.connect(lambda error: self._answered(report, None))
        QtCore.QTimer.singleShot(ANSWER_TIME, connection, lambda: self._answered(report, None))
        connection.connectToServer(getPlace())

    def _answered(self, report, answer):
        """ok, later, no (Stremio does not know this video), or None if StremBloom is closed or an older one"""
        id_ = report["id"]
        connection = self._asked.pop(id_, None)
        if connection is None:
            return
        connection.deleteLater()
        if answer is not None:
            self._waiting.remember()
        if not report["finished"]:
            if report["link"] == self._link and answer in ("ok", "no"):
                self._isKnown = True
            return
        if answer in ("ok", "no"):
            self._waiting.remove(id_)
            if answer == "ok":
                self._client.ui.showMessage(getMessage("watched-notification"), noPlayer=True)
            return
        wait = RETRY if answer is None else self._retryTime.get(id_, RETRY)
        self._retryAt[id_] = time.monotonic() + wait
        self._retryTime[id_] = min(wait * 2, LONGEST_RETRY)

    def _retry(self):
        if not self.isOn():
            return
        for report in self._waiting.getAll():
            if report["id"] not in self._asked and time.monotonic() >= self._retryAt.get(report["id"], 0):
                self._send(report)
                return  # One each time

    def close(self):
        """SyncBloom stops. A finished video is in the file, the place in an unfinished one is told now or never."""
        self._timer.stop()
        for connection in self._asked.values():
            connection.blockSignals(True)
        report = self._getPlace()
        if not report:
            return
        connection = QtNetwork.QLocalSocket()
        connection.connectToServer(getPlace())
        if connection.waitForConnected(CLOSE_TIME):
            connection.write(json.dumps(report).encode("utf-8") + b"\n")
            connection.waitForBytesWritten(CLOSE_TIME)
            connection.waitForReadyRead(CLOSE_TIME)  # On Windows, what was not read yet is gone when we hang up
            connection.disconnectFromServer()
