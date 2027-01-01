# Part of SyncBloom, GPL-3.0. Shows mpv inside the room window.
#
# mpv.py talks to mpv the same way as when mpv has its own window. Only the picture, the mouse and the keys go through here.
# Linux: mpv's library draws into a part of our window (a window of another program can't be put in ours on Wayland).
# Windows: the normal mpv.exe, that mpv itself can put in a window (--wid).
# Anything that does not work here ends in VideoError, and then mpv gets its own window, as before.
import ctypes
import json
import locale
import os
import queue
import shutil
import subprocess
import threading

from PySide6 import QtCore, QtDBus, QtGui, QtWidgets  # Not through vendor/Qt.py: that leaves out the parts for drawing
from PySide6.QtCore import Qt

from syncplay.messages import getMessage
from syncplay.utils import getFlatpakName, isLinux, isWindows

WHEEL_STEP = 120  # One click of a normal mouse wheel
COMMAND_LINE_ENDINGS = ("-append", "-add", "-pre", "-set", "-remove", "-del", "-clr", "-toggle")
COMMAND_LINE_NAMES = ("sub-file", "audio-file", "external-file", "glsl-shader")
HIDE_MOUSE_AFTER = 1000  # Milliseconds, in full screen
OWN_WINDOW_OPTIONS = ("vo", "wid")  # Someone who chose these wants something else than our window

KEYS = {Qt.Key_Escape: "ESC", Qt.Key_Tab: "TAB", Qt.Key_Backtab: "TAB", Qt.Key_Backspace: "BS", Qt.Key_Return: "ENTER",
        Qt.Key_Enter: "KP_ENTER", Qt.Key_Insert: "INS", Qt.Key_Delete: "DEL", Qt.Key_Home: "HOME", Qt.Key_End: "END",
        Qt.Key_Left: "LEFT", Qt.Key_Up: "UP", Qt.Key_Right: "RIGHT", Qt.Key_Down: "DOWN", Qt.Key_PageUp: "PGUP",
        Qt.Key_PageDown: "PGDWN", Qt.Key_Space: "SPACE", Qt.Key_Print: "PRINT", Qt.Key_Menu: "MENU"}
KEYS.update({getattr(Qt, "Key_F{}".format(number)): "F{}".format(number) for number in range(1, 13)})
BUTTONS = {Qt.LeftButton: "MBTN_LEFT", Qt.MiddleButton: "MBTN_MID", Qt.RightButton: "MBTN_RIGHT",
           Qt.BackButton: "MBTN_BACK", Qt.ForwardButton: "MBTN_FORWARD"}


class VideoError(Exception):
    pass


def getKeyName(event):
    """The name mpv has for a key, or None."""
    modifiers = event.modifiers()
    prefix = "".join(name for flag, name in ((Qt.ControlModifier, "Ctrl+"), (Qt.AltModifier, "Alt+"), (Qt.MetaModifier, "Meta+")) if modifiers & flag)
    if event.key() in KEYS:
        return prefix + ("Shift+" if modifiers & Qt.ShiftModifier else "") + KEYS[event.key()]
    text = event.text()
    if prefix and (not text or not text.isprintable()) and 32 < event.key() < 127:  # Ctrl+g gives a control character
        text = chr(event.key())
        text = text if modifiers & Qt.ShiftModifier else text.lower()
    if not text or not text.isprintable():
        return None
    return prefix + ("SHARP" if text == "#" else text)


def isHdrOn(screen):
    """Is HDR switched on for this screen? KDE knows. Others can't tell us, and then the video is shown as normal."""
    if QtWidgets.QApplication.platformName() != "wayland":
        return False
    if getFlatpakName():
        return isHdrOnInSettings(screen.name())
    tool = shutil.which("kscreen-doctor")
    if not tool:
        return False
    try:
        answer = subprocess.run([tool, "-j"], capture_output=True, timeout=3, check=True).stdout
        return any(output.get("name") == screen.name() and output.get("hdr") is True for output in json.loads(answer)["outputs"])
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, AttributeError) as e:
        print("Could not see if HDR is on: {}".format(e))
        return False


def isHdrOnInSettings(name):
    """A Flatpak can't ask KDE, but may read where KDE keeps it. It sees how that was when SyncBloom started."""
    path = os.path.join(os.environ.get("HOST_XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "kwinoutputconfig.json")
    if not os.path.isfile(path):  # Not KDE
        return False
    try:
        with open(path, encoding="utf-8") as file:
            outputs = next(part["data"] for part in json.load(file) if part["name"] == "outputs")
        return any(output.get("connectorName") == name and output.get("highDynamicRange") is True for output in outputs)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration) as e:
        print("Could not see if HDR is on: {}".format(e))
        return False


class _Param(ctypes.Structure):
    _fields_ = [("type", ctypes.c_int), ("data", ctypes.c_void_p)]


class _Target(ctypes.Structure):
    _fields_ = [("fbo", ctypes.c_int), ("width", ctypes.c_int), ("height", ctypes.c_int), ("format", ctypes.c_int)]


_FIND = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p)
_UPDATE = ctypes.CFUNCTYPE(None, ctypes.c_void_p)


class _OpenGL(ctypes.Structure):
    _fields_ = [("find", _FIND), ("context", ctypes.c_void_p)]


def _parameters(*pairs):
    """The numbers are from mpv's render.h."""
    return (_Param * (len(pairs) + 1))(*[_Param(kind, ctypes.cast(data, ctypes.c_void_p)) for kind, data in pairs], _Param(0, None))


def _loadLibrary():
    try:
        library = ctypes.CDLL("libmpv.so.2")
    except OSError as e:
        raise VideoError(str(e))
    pointer, text = ctypes.c_void_p, ctypes.c_char_p
    for name, answer, arguments in (
            ("mpv_create", pointer, []), ("mpv_initialize", ctypes.c_int, [pointer]), ("mpv_terminate_destroy", None, [pointer]),
            ("mpv_set_option_string", ctypes.c_int, [pointer, text, text]), ("mpv_set_property_string", ctypes.c_int, [pointer, text, text]),
            ("mpv_wait_event", ctypes.POINTER(ctypes.c_int), [pointer, ctypes.c_double]), ("mpv_command_async", ctypes.c_int, [pointer, ctypes.c_uint64, ctypes.POINTER(text)]), ("mpv_error_string", text, [ctypes.c_int]),
            ("mpv_render_context_create", ctypes.c_int, [ctypes.POINTER(pointer), pointer, ctypes.POINTER(_Param)]),
            ("mpv_render_context_render", ctypes.c_int, [pointer, ctypes.POINTER(_Param)]), ("mpv_render_context_update", ctypes.c_uint64, [pointer]),
            ("mpv_render_context_set_update_callback", None, [pointer, _UPDATE, pointer]), ("mpv_render_context_free", None, [pointer])):
        function = getattr(library, name)
        function.restype, function.argtypes = answer, arguments
    return library


class LibraryPlayer(object):
    """mpv in our own program. It draws when the window asks for it."""

    def __init__(self, window, socketPath, arguments):
        self.window = window
        self.renderer = ctypes.c_void_p()
        self.handle = None
        self.library = _loadLibrary()
        self.context = QtGui.QOpenGLContext()
        self.context.setFormat(window.requestedFormat())
        if not self.context.create() or not self.context.makeCurrent(window):
            raise VideoError("no OpenGL")
        locale.setlocale(locale.LC_NUMERIC, "C")  # mpv refuses to start with a decimal comma
        self.handle = self.library.mpv_create()
        if not self.handle:
            raise VideoError("mpv did not start")
        # The library leaves these out, while mpv in its own window has them
        options = {"config": "yes", "osc": "yes", "load-scripts": "yes", "input-default-bindings": "yes", "input-vo-keyboard": "yes",
                   "input-media-keys": "yes", "ytdl": "yes", "terminal": "no", "hwdec": "auto-safe"}
        # On a command line there are shorter ways to write some of them
        arguments = dict((name[3:], "no") if name.startswith("no-") and not value else ("scripts" if name == "script" else name, value)
                         for name, value in arguments.items())
        # These only exist on a command line and in a settings file, so they go through a file. %5% says how long the value is
        lines = {name: arguments.pop(name) for name in list(arguments) if name.endswith(COMMAND_LINE_ENDINGS) or name in COMMAND_LINE_NAMES}
        if lines:
            with open(socketPath + ".conf", "wb") as file:
                for name, value in lines.items():
                    value = str(value).encode()
                    file.write(b"%s=%%%d%%%s\n" % (name.encode(), len(value), value))
        options.update(arguments)
        try:
            for name, value in options.items():
                self._check(self.library.mpv_set_option_string(self.handle, name.encode(), str(value).encode()), name)
            if lines:
                self._check(self.library.mpv_set_option_string(self.handle, b"include", file.name.encode()), ", ".join(lines))
            self._check(self.library.mpv_initialize(self.handle), "start")
            # The person's own mpv.conf was read just now. What SyncBloom needs goes on top of that.
            for name, value in dict(arguments, vo="libmpv").items():
                if name not in ("scripts", "include", "input-ipc-server") and not any(line.startswith(name + "-") for line in lines):
                    self._check(self.library.mpv_set_property_string(self.handle, name.encode(), str(value).encode()), name)
            self.setHdr(window.isHdr)
            self._find = _FIND(lambda context, name: int(self.context.getProcAddress(QtCore.QByteArray(name)) or 0))
            opengl = _OpenGL(self._find, None)
            self._check(self.library.mpv_render_context_create(ctypes.byref(self.renderer), self.handle, _parameters(
                (1, ctypes.c_char_p(b"opengl")), (2, ctypes.pointer(opengl)))), "OpenGL")
            self._update = _UPDATE(lambda context: window.pictureReady.emit())
            self.library.mpv_render_context_set_update_callback(self.renderer, self._update, None)
            self._check(self.library.mpv_set_property_string(self.handle, b"input-ipc-server", socketPath.encode()), "socket")
        except VideoError:
            self.close()
            raise

    def _check(self, answer, what):
        if answer < 0:
            raise VideoError("{}: {}".format(what, self.library.mpv_error_string(answer).decode()))

    def setHdr(self, isHdr):
        for name, value in (("target-trc", "pq" if isHdr else "auto"), ("target-prim", "bt.2020" if isHdr else "auto")):
            self._check(self.library.mpv_set_property_string(self.handle, name.encode(), value.encode()), name)

    def command(self, *words):
        if not self.handle:
            return
        # mpv keeps an answer to every command until someone takes it, and with about 1000 of them it takes no more
        # commands. Every move of the mouse is one. The first number of an event is its kind, 0 is that there is none.
        while self.library.mpv_wait_event(self.handle, 0)[0]:
            pass
        answer = self.library.mpv_command_async(self.handle, 0, (ctypes.c_char_p * (len(words) + 1))(*[str(word).encode() for word in words], None))
        if answer < 0:
            print("mpv did not take {}: {}".format(words[0], self.library.mpv_error_string(answer).decode()))

    def draw(self):
        if not self.renderer or not self.window.isExposed() or not self.context.makeCurrent(self.window):
            return
        scale = self.window.devicePixelRatio()
        target = _Target(self.context.defaultFramebufferObject(), round(self.window.width() * scale), round(self.window.height() * scale), 0)
        self.library.mpv_render_context_update(self.renderer)
        self.library.mpv_render_context_render(self.renderer, _parameters(
            (3, ctypes.pointer(target)), (4, ctypes.pointer(ctypes.c_int(1))), (12, ctypes.pointer(ctypes.c_int(0)))))  # 12: don't wait, the window must stay quick
        self.context.swapBuffers(self.window)

    def close(self):
        if self.renderer:
            self.context.makeCurrent(self.window)
            self.library.mpv_render_context_free(self.renderer)
            self.renderer = ctypes.c_void_p()
            self.context.doneCurrent()
        if self.handle:
            # A link that does not answer can take a while to stop
            handle, self.handle = self.handle, None
            self.ending = threading.Thread(target=self.library.mpv_terminate_destroy, args=(handle,), name="mpv ending", daemon=True)
            self.ending.start()


class ProgramPlayer(object):
    """The normal mpv.exe, that sits in our window. Its commands wait for an answer, so they go through a queue."""

    def __init__(self, window):
        self.window = window
        self.mpv = None
        self.isReached = False
        self.queue = queue.Queue()
        threading.Thread(target=self._sendAll, name="mpv input", daemon=True).start()

    def command(self, *words):
        if self.mpv:
            self.queue.put(words)

    def _sendAll(self):
        for words in iter(self.queue.get, None):
            if words[0] == "mouse" and not self.queue.empty() and self.queue.queue[0] and self.queue.queue[0][0] == "mouse":
                continue  # Only the last place matters, but a click must know its own
            try:
                self.mpv.command(*words)
            except Exception as e:  # mpv is closing: that is reported by mpv.py
                print("mpv did not take {}: {}".format(words[0], e))

    def draw(self):
        """mpv draws by itself. Its window must not take the mouse: then Windows gives that to ours."""
        if not self.isReached:
            user32 = ctypes.windll.user32
            user32.FindWindowExW.restype = ctypes.c_void_p
            user32.FindWindowExW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p]
            user32.EnableWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
            child = user32.FindWindowExW(int(self.window.winId()), None, "mpv", None)
            if child:
                user32.EnableWindow(child, 0)
                self.isReached = True

    def setHdr(self, isHdr):
        pass  # mpv sees that itself here

    def close(self):
        self.mpv = None
        self.queue.put(None)


class VideoWindow(QtGui.QWindow):
    pictureReady = QtCore.Signal()

    def __init__(self, owner):
        super(VideoWindow, self).__init__()
        self.owner = owner
        self.player = None
        self.isHdr = False
        self.turned = QtCore.QPoint()
        self.setSurfaceType(QtGui.QSurface.OpenGLSurface if isLinux() else QtGui.QSurface.RasterSurface)
        self.pictureReady.connect(self.requestUpdate)
        self.screenChanged.connect(lambda screen: QtCore.QTimer.singleShot(0, self.checkHdr))
        self.mouseTimer = QtCore.QTimer(self)
        self.mouseTimer.setSingleShot(True)
        self.mouseTimer.setInterval(HIDE_MOUSE_AFTER)
        self.mouseTimer.timeout.connect(self.hideMouse)

    def prepare(self):
        """Make the real window, for HDR if the screen has that on."""
        self.isHdr = isLinux() and isHdrOn(self.screen())
        look = QtGui.QSurfaceFormat()
        look.setSwapInterval(0)  # Else the whole app waits for the screen
        if QtWidgets.QApplication.platformName() == "wayland":  # Also without HDR: mpv can only go on drawing if the new window has the same
            for setBits, bits in ((look.setRedBufferSize, 10), (look.setGreenBufferSize, 10), (look.setBlueBufferSize, 10), (look.setAlphaBufferSize, 2)):
                setBits(bits)
        if self.isHdr:
            look.setColorSpace(QtGui.QColorSpace(QtGui.QColorSpace.Primaries.Bt2020, QtGui.QColorSpace.TransferFunction.St2084))
        wasVisible = self.isVisible()
        self.destroy()
        self.setFormat(look)
        self.create()
        self.setVisible(wasVisible)

    def checkHdr(self):
        """The window went to another screen, that may be without HDR."""
        if self.player and isLinux() and isHdrOn(self.screen()) != self.isHdr:
            # A real window can't change this, so it becomes a new one. Without hiding it first, that one stays invisible
            hadKeys = self.owner.box.hasFocus()
            self.owner.box.hide()
            self.prepare()
            self.owner.box.show()
            if hadKeys:
                self.owner.takeKeys()
            self.player.setHdr(self.isHdr)
            self.requestUpdate()

    def send(self, *words):
        if self.player:
            self.player.command(*words)

    def hideMouse(self):
        if self.owner.isFullScreen:
            self.setCursor(Qt.BlankCursor)

    def event(self, event):
        kind = event.type()
        if kind == QtCore.QEvent.UpdateRequest:
            if self.player:
                self.player.draw()
            return True
        if kind in (QtCore.QEvent.DragEnter, QtCore.QEvent.DragMove, QtCore.QEvent.Drop):  # Opening a file by dropping it
            return QtCore.QCoreApplication.sendEvent(self.owner.window(), event)
        if kind == QtCore.QEvent.Leave:
            self.send("keypress", "MOUSE_LEAVE")
        elif kind == QtCore.QEvent.FocusOut:
            self.send("keyup")  # Else a key can stay down for ever
        return super(VideoWindow, self).event(event)

    def exposeEvent(self, event):
        if self.isExposed():
            self.requestUpdate()

    def resizeEvent(self, event):
        self.requestUpdate()

    def mouseMoveEvent(self, event):
        place, scale = event.position(), self.devicePixelRatio()
        self.send("mouse", round(place.x() * scale), round(place.y() * scale))
        self.unsetCursor()
        self.mouseTimer.start()

    def mousePressEvent(self, event):
        self.requestActivate()
        if event.button() in BUTTONS:
            self.mouseMoveEvent(event)
            self.send("keydown", BUTTONS[event.button()])

    def mouseDoubleClickEvent(self, event):
        self.mousePressEvent(event)  # mpv sees by itself that it is the second one

    def mouseReleaseEvent(self, event):
        if event.button() in BUTTONS:
            self.send("keyup", BUTTONS[event.button()])

    def wheelEvent(self, event):
        """A touchpad sends many small turns. mpv takes a step for each one, and sideways that is a jump for the whole room."""
        turn, old = event.angleDelta(), self.turned
        self.turned = QtCore.QPoint(*(new + (before if new * before > 0 else 0) for new, before in ((turn.x(), old.x()), (turn.y(), old.y()))))
        if abs(turn.y()) >= abs(turn.x()):
            self.turned.setX(0)
            steps, names = int(self.turned.y() / WHEEL_STEP), ("WHEEL_UP", "WHEEL_DOWN")
            self.turned.setY(self.turned.y() - steps * WHEEL_STEP)
        else:
            self.turned.setY(0)
            steps, names = int(self.turned.x() / WHEEL_STEP), ("WHEEL_LEFT", "WHEEL_RIGHT")
            self.turned.setX(self.turned.x() - steps * WHEEL_STEP)
        for _ in range(abs(steps)):
            self.send("keypress", names[steps < 0])

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_F11:
            self.owner.switchFullScreen()
            return
        name = getKeyName(event)
        if name and not event.isAutoRepeat():  # mpv repeats by itself
            self.send("keydown", name)

    def keyReleaseEvent(self, event):
        if not event.isAutoRepeat():
            self.send("keyup")


class Video(QtWidgets.QStackedWidget):
    """The place for the video in the room window."""
    ended = QtCore.Signal(object)
    fullScreenAsked = QtCore.Signal(bool)
    pauseChanged = QtCore.Signal(bool)

    def __init__(self):
        super(Video, self).__init__()
        self.isFullScreen = False
        self.awake = None
        self.empty = QtWidgets.QLabel(getMessage("video-empty-note"))
        self.empty.setObjectName("empty")
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setWordWrap(True)
        self.addWidget(self.empty)
        self.picture = VideoWindow(self)
        self.box = QtWidgets.QWidget.createWindowContainer(self.picture)
        self.box.setFocusPolicy(Qt.StrongFocus)
        self.addWidget(self.box)
        self.ended.connect(self._end)
        self.pauseChanged.connect(self.keepAwake)

    @staticmethod
    def isPossible(playerClass, arguments):
        from syncplay.players.mpv import MpvPlayer
        chosen = [argument.lstrip("-").split("=")[0] for argument in arguments or []]
        return playerClass is MpvPlayer and QtWidgets.QApplication.platformName() in ("wayland", "xcb", "windows") \
            and (isLinux() or isWindows()) and not any(name in chosen for name in OWN_WINDOW_OPTIONS)

    def start(self, makeMpv, socketPath, arguments):
        """Start mpv here. makeMpv connects to it, the same as for mpv with its own window."""
        self._end(self.picture.player)
        self.setCurrentWidget(self.box)
        self.picture.prepare()
        try:
            if isWindows():
                player = ProgramPlayer(self.picture)
                mpv = player.mpv = makeMpv(dict(arguments, wid=int(self.picture.winId())))
            else:
                player = LibraryPlayer(self.picture, socketPath, {name.replace("_", "-"): value for name, value in arguments.items()})
                self.picture.player = player
                mpv = makeMpv(None)
        except Exception:
            self._end(self.picture.player)
            raise
        self.picture.player = player
        mpv.bind_property_observer("fullscreen", lambda name, value: self.fullScreenAsked.emit(bool(value)))
        mpv.bind_property_observer("pause", lambda name, value: self.pauseChanged.emit(value is not False))
        self.picture.requestUpdate()
        if not self.isTyping():
            self.takeKeys()
        return mpv, player

    def _end(self, player):
        if player is None:
            return
        player.close()
        if player is self.picture.player:
            self.picture.player = None
            self.setCurrentWidget(self.empty)
            self.keepAwake(True)
            self.fullScreenAsked.emit(False)

    def close_(self):
        """The app ends. mpv must be gone before Qt is."""
        player = self.picture.player
        self._end(player)
        if hasattr(player, "ending"):
            player.ending.join(3)

    def isTyping(self):
        """Someone who is writing something must not lose the keys to the video."""
        field = QtWidgets.QApplication.focusWidget()
        return isinstance(field, (QtWidgets.QLineEdit, QtWidgets.QAbstractSpinBox)) and bool(field.text())

    def switchFullScreen(self):
        self.picture.send("cycle", "fullscreen")

    def takeKeys(self):
        self.box.setFocus()
        self.picture.requestActivate()

    def keepAwake(self, isPaused):
        """The screen stays on while the video plays. mpv on Windows does that itself."""
        if not isLinux() or isPaused == (self.awake is None):
            return
        if isPaused:
            self.awake = None
            QtDBus.QDBusConnection.disconnectFromBus("syncbloom-awake")  # That also ends the request
        else:
            self.awake = QtDBus.QDBusConnection.connectToBus(QtDBus.QDBusConnection.SessionBus, "syncbloom-awake")
            request = QtDBus.QDBusMessage.createMethodCall("org.freedesktop.ScreenSaver", "/org/freedesktop/ScreenSaver", "org.freedesktop.ScreenSaver", "Inhibit")
            request.setArguments(["SyncBloom", "Watching a video"])
            self.awake.asyncCall(request)
