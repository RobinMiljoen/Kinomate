# Part of SyncBloom, GPL-3.0. Updates SyncBloom when it is a Flatpak. A Flatpak may not change itself, so it asks Flatpak to do that:
# Flatpak asks the person, gets the new version from our page and only takes it if it has our signature.
# https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.Flatpak.html
import subprocess

from PySide6 import QtCore, QtDBus

SERVICE, PLACE, NAME = "org.freedesktop.portal.Flatpak", "/org/freedesktop/portal/Flatpak", "org.freedesktop.portal.Flatpak"
RUNNING, NOTHING_NEW, DONE, FAILED = range(4)
LONGEST_WAIT = 600000  # Milliseconds without any news. The person may take a while to answer Flatpak's question


class FlatpakError(Exception):
    pass


class _Update(QtCore.QObject):
    def __init__(self, progress):
        super().__init__()
        self._progress = progress
        self._loop = QtCore.QEventLoop()
        self._timer = QtCore.QTimer()
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._tooLate)
        self._error = None

    def run(self):
        bus = QtDBus.QDBusConnection.connectToBus(QtDBus.QDBusConnection.SessionBus, "syncbloom-update")
        try:
            place = self._call(bus, PLACE, NAME, "CreateUpdateMonitor", [{}])[0].path()
            monitor = NAME + ".UpdateMonitor"
            if not bus.connect(SERVICE, place, monitor, "Progress", self, QtCore.SLOT("hear(QVariantMap)")):
                raise FlatpakError(bus.lastError().message())
            self._timer.start(LONGEST_WAIT)
            self._call(bus, place, monitor, "Update", ["", {}])
            self._loop.exec()
            self._call(bus, place, monitor, "Close", [])
        finally:
            self._timer.stop()
            self._timer = self._loop = None  # They must end in this thread
            QtDBus.QDBusConnection.disconnectFromBus("syncbloom-update")
        if self._error:
            raise FlatpakError(self._error)

    def _call(self, bus, place, interface, name, arguments):
        message = QtDBus.QDBusMessage.createMethodCall(SERVICE, place, interface, name)
        message.setArguments(arguments)
        answer = bus.call(message)
        if answer.type() != QtDBus.QDBusMessage.ReplyMessage:
            raise FlatpakError("{}: {}".format(name, answer.errorMessage()))
        return answer.arguments()

    @QtCore.Slot("QVariantMap")
    def hear(self, news):
        self._timer.start(LONGEST_WAIT)
        status = news.get("status")
        if status == RUNNING:
            self._progress(int(news.get("progress", 0)))
        elif status == DONE:
            self._end(None)
        else:
            self._end("nothing new" if status == NOTHING_NEW else news.get("error_message") or news.get("error") or "no reason given")

    @QtCore.Slot()
    def _tooLate(self):
        self._end("Flatpak did not answer")

    def _end(self, error):
        self._error = error
        self._loop.quit()


def install(progress):
    """Waits until the new version is there. Not in the thread of the window."""
    _Update(progress).run()


def startNewVersion():
    """It waits for this one to close, like every second SyncBloom does."""
    subprocess.Popen(["flatpak-spawn", "--latest-version", "syncbloom"], stdin=subprocess.DEVNULL, start_new_session=True)
