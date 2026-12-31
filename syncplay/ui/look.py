# Part of Kinomate, GPL-3.0. The look of the start window and the room window.
#
# Syncplay's own code still makes every button, list and menu, and still does the work. This file only gives them
# another place: what you need all the time is in the room window, the rest is in the menu and in two extra windows.
import time

from syncplay import constants, utils
from syncplay.messages import getMessage
from syncplay.players import glow
from syncplay.utils import getTitle
from syncplay.vendor.Qt import QtCore, QtGui, QtWidgets
from syncplay.vendor.Qt.QtCore import Qt

DARK = {"bg": "#2A2A2B", "side": "#232324", "field": "#1C1C1D", "line": "#3D3D3F", "text": "#E6E6E6", "dim": "#A0A0A3",
        "button": "#3A3A3C", "over": "#474749", "main": "#3A6EA5", "mainover": "#467DB8", "ready": "#6DB07F", "error": "#E58A8A"}
LIGHT = {"bg": "#FAFAFA", "side": "#F0F0F1", "field": "#FFFFFF", "line": "#CFCFD2", "text": "#232325", "dim": "#66666B",
         "button": "#EDEDEF", "over": "#E0E0E3", "main": "#2F659E", "mainover": "#27578A", "ready": "#2B7440", "error": "#A8322F"}
PEOPLE_COLOURS = ("#4C7A9E", "#8A6A4A", "#5F7D5A", "#8A5A6B", "#6B6799", "#7A7345")
STYLE = """
QMainWindow, QDialog, QMessageBox, QInputDialog, QWidget#start {{ background: {bg}; }}
QWidget {{ color: {text}; }}
QFrame#top {{ border: 0; border-bottom: 1px solid {line}; }}
QFrame#side {{ background: {side}; border: 0; border-left: 1px solid {line}; }}
QFrame#note {{ background: {side}; border: 0; border-bottom: 1px solid {line}; border-left: 3px solid {main}; }}
QFrame#now {{ border: 0; border-bottom: 1px solid {line}; }}
QLabel#dim {{ color: {dim}; }}
QLabel#error {{ color: {error}; }}
QLineEdit, QComboBox, QSpinBox, QPlainTextEdit, QTextEdit {{ background: {field}; border: 1px solid {line}; border-radius: 3px; padding: 5px 8px; selection-background-color: {main}; selection-color: #FFFFFF; }}
QComboBox::drop-down {{ border: 0; width: 22px; }}
QComboBox::down-arrow {{ image: url("{arrow}"); width: 12px; height: 12px; }}
QComboBox QAbstractItemView, QTreeView, QListWidget {{ background: {field}; border: 1px solid {line}; selection-background-color: {main}; selection-color: #FFFFFF; }}
QTextBrowser {{ background: {field}; border: 1px solid {line}; border-radius: 3px; }}
QTextBrowser#chat, QListWidget#people {{ background: transparent; border: 0; }}
QHeaderView::section {{ background: {side}; border: 0; border-bottom: 1px solid {line}; padding: 4px; }}
QPushButton, QToolButton {{ background: {button}; border: 1px solid {line}; border-radius: 3px; padding: 6px 12px; }}
QPushButton:hover, QToolButton:hover {{ background: {over}; }}
QPushButton:disabled {{ color: {dim}; }}
QPushButton:focus, QToolButton:focus, QLineEdit:focus, QComboBox:focus {{ border-color: {mainover}; }}
QPushButton[main="true"] {{ background: {main}; border-color: {main}; color: #FFFFFF; }}
QPushButton[main="true"]:hover {{ background: {mainover}; }}
QPushButton[main="true"]:disabled {{ background: {button}; border-color: {line}; color: {dim}; }}
QPushButton#link {{ background: transparent; border: 0; padding: 0; color: {dim}; text-decoration: underline; }}
QToolButton::menu-indicator {{ image: none; width: 0; }}
QScrollBar:vertical {{ background: transparent; border: 0; width: 10px; margin: 0; }}
QScrollBar:horizontal {{ background: transparent; border: 0; height: 10px; margin: 0; }}
QScrollBar::handle {{ background: {line}; border-radius: 3px; margin: 2px; min-height: 24px; min-width: 24px; }}
QScrollBar::handle:hover {{ background: {dim}; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; border: 0; width: 0; height: 0; }}
QMenu {{ background: {bg}; border: 1px solid {line}; padding: 4px 0; }}
QMenu::item {{ padding: 5px 22px; }}
QMenu::item:selected {{ background: {main}; color: #FFFFFF; }}
QMenu::item:disabled {{ color: {dim}; }}
QMenu::separator {{ height: 1px; background: {line}; margin: 4px 0; }}
"""


def getStyle(colours):
    return STYLE.format(arrow=utils.findResourcePath("look-arrow.png").replace("\\", "/"), **colours)


def getColours():
    """Dark or light, the same as the rest of the computer."""
    return DARK if QtWidgets.QApplication.palette().window().color().lightness() < 128 else LIGHT


def makeIcon(name, colour):
    picture = QtGui.QPixmap(48, 48)  # Three times as big, so it is also sharp on a screen with scaling
    picture.fill(Qt.transparent)
    painter = QtGui.QPainter(picture)
    painter.setRenderHint(QtGui.QPainter.Antialiasing)
    painter.scale(3, 3)
    pen = QtGui.QPen(QtGui.QColor(colour), 1.3)
    pen.setJoinStyle(Qt.RoundJoin)
    pen.setCapStyle(Qt.RoundCap)
    painter.setPen(pen)
    lines = {
        "paste": (((5.5, 3), (3.5, 3), (3.5, 13.5), (12.5, 13.5), (12.5, 3), (10.5, 3)), ((5.5, 1.8), (10.5, 1.8), (10.5, 4.2), (5.5, 4.2), (5.5, 1.8))),
        "file": (((1.8, 12.8), (1.8, 3.2), (6.2, 3.2), (7.7, 4.9), (14.2, 4.9), (14.2, 12.8), (1.8, 12.8)),),
        "menu": (((2.5, 4.5), (13.5, 4.5)), ((2.5, 8), (13.5, 8)), ((2.5, 11.5), (13.5, 11.5)))}
    for line in lines[name]:
        painter.drawPolyline(QtGui.QPolygonF([QtCore.QPointF(x, y) for x, y in line]))
    painter.end()
    return QtGui.QIcon(picture)


def makeMain(button, isMain=True):
    """The blue button: the thing you most likely want to do."""
    button.setProperty("main", isMain)
    button.style().unpolish(button)
    button.style().polish(button)


def escape(text):
    return str(text).replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br />")


class ShortLabel(QtWidgets.QLabel):
    """A label that ends in ... if it does not fit, so a long name cannot make the window wider."""

    def minimumSizeHint(self):
        return QtCore.QSize(40, super(ShortLabel, self).minimumSizeHint().height())

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.drawText(self.rect(), Qt.AlignLeft | Qt.AlignVCenter, self.fontMetrics().elidedText(self.text(), Qt.ElideRight, self.width()))


class PeopleDelegate(QtWidgets.QStyledItemDelegate):
    def __init__(self, colours, parent):
        super(PeopleDelegate, self).__init__(parent)
        self.colours = colours

    def sizeHint(self, option, index):
        lines = 2 if index.data(Qt.UserRole + 2) else 1
        return QtCore.QSize(120, max(34, option.fontMetrics.height() * lines + 8))

    def paint(self, painter, option, index):
        name, status, note = index.data(Qt.UserRole), index.data(Qt.UserRole + 1), index.data(Qt.UserRole + 2)
        painter.save()
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        area, height = option.rect, option.fontMetrics.height()
        top = area.top() + (area.height() - height * (2 if note else 1)) // 2
        circle = QtCore.QRect(area.left(), area.top() + (area.height() - 24) // 2, 24, 24)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QtGui.QColor(PEOPLE_COLOURS[sum(name.encode("utf-8")) % len(PEOPLE_COLOURS)]))
        painter.drawEllipse(circle)
        painter.setPen(QtGui.QColor("#FFFFFF"))
        painter.drawText(circle, Qt.AlignCenter, name[:1].upper())
        painter.setPen(QtGui.QColor(self.colours["ready"] if index.data(Qt.UserRole + 3) else self.colours["dim"]))
        statusWidth = option.fontMetrics.horizontalAdvance(status)
        painter.drawText(QtCore.QRect(area.right() - statusWidth, top, statusWidth + 1, height), Qt.AlignLeft | Qt.AlignVCenter, status)
        left = circle.right() + 9
        width = area.right() - statusWidth - 8 - left
        painter.setPen(QtGui.QColor(self.colours["text"]))
        painter.drawText(QtCore.QRect(left, top, width, height), Qt.AlignLeft | Qt.AlignVCenter, option.fontMetrics.elidedText(name, Qt.ElideRight, width))
        if note:
            width = area.right() - left
            painter.setPen(QtGui.QColor(self.colours["dim"]))
            painter.drawText(QtCore.QRect(left, top + height, width, height), Qt.AlignLeft | Qt.AlignVCenter, option.fontMetrics.elidedText(note, Qt.ElideRight, width))
        painter.restore()


class RoomLook(object):
    """Gives everything in the room window its place."""

    def __init__(self, window):
        self.window = window
        self.colours = getColours()
        window.setStyleSheet(getStyle(self.colours))
        self._chatStarted = False
        self._people = None
        self.makeLogWindow()
        self.makeRoomsWindow()

        layout = window.mainLayout
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        for unused in (window.topSplit, window.bottomFrame):
            layout.removeWidget(unused)
            unused.hide()
        layout.addWidget(self.makeTop())
        layout.addWidget(self.makeLinkNote())
        layout.addWidget(self.makeClosedNote())
        body = QtWidgets.QHBoxLayout()
        body.setSpacing(0)
        body.addLayout(self.makeMiddle(), 1)
        body.addWidget(self.makeSide())
        layout.addLayout(body, 1)
        window.setMinimumSize(560, 380)

        self.timer = QtCore.QTimer(window)
        self.timer.timeout.connect(self.updateNow)
        self.timer.start(500)
        self.updateNow()
        self.updateReady()

    def makeTop(self):
        window = self.window
        top = QtWidgets.QFrame()
        top.setObjectName("top")
        layout = QtWidgets.QHBoxLayout(top)
        layout.setContentsMargins(12, 10, 12, 10)
        window.linkInput = QtWidgets.QLineEdit()
        window.linkInput.setPlaceholderText(getMessage("linkinput-hint"))
        window.linkInput.returnPressed.connect(window.playTypedLink)
        layout.addWidget(window.linkInput, 1)
        window.pasteLinkButton.setIcon(makeIcon("paste", self.colours["text"]))
        window.openVideoButton.setIcon(makeIcon("file", self.colours["text"]))
        layout.addWidget(window.pasteLinkButton)
        layout.addWidget(window.openVideoButton)
        window.menuButton = QtWidgets.QToolButton()
        window.menuButton.setIcon(makeIcon("menu", self.colours["text"]))
        window.menuButton.setToolTip(getMessage("menu-tooltip"))
        window.menuButton.setAccessibleName(getMessage("menu-tooltip"))
        window.menuButton.setPopupMode(QtWidgets.QToolButton.InstantPopup)
        window.menuButton.setMenu(self.makeMenu())
        layout.addWidget(window.menuButton)
        return top

    def makeMenu(self):
        window = self.window
        menu = QtWidgets.QMenu(window)
        menu.addAction(getMessage("rooms-window-title"), self.showRooms)
        menu.addAction(getMessage("log-window-title"), self.showLog)
        menu.addSeparator()
        for action in (window.playAction, window.pauseAction, window.seekAction, window.unseekAction):
            menu.addAction(action)
        menu.addSeparator()
        self.makeGlowMenu(menu)
        more = menu.addMenu(getMessage("more-menu-label"))
        for action in (window.playbackAction, window.autoplayAction, window.hideEmptyRoomsAction, window.editroomsAction, None,
                       window.openAction, window.setTrustedDomainsAction, window.setoffsetAction, None,
                       window.createcontrolledroomAction, window.identifyascontroller, window.reconnectAction):
            if action is None:
                more.addSeparator()
            else:
                more.addAction(action)
        menu.addSeparator()
        for action in (window.userguideAction, window.about, window.exitAction):
            menu.addAction(action)
        for action in menu.actions() + more.actions():
            action.setIcon(QtGui.QIcon())
        if window.editMenu is None:  # Only macOS has a real menu bar, at the top of the screen
            window.menuBar.hide()
        return menu

    def makeGlowMenu(self, menu):
        self.glowMenu = menu.addMenu(getMessage("glow-menu-label"))
        self.glowChoices = []
        for nits in (0,) + constants.GLOW_STRENGTHS:
            name = "glow-standard-label" if nits == constants.GLOW_STANDARD else "glow-nits-label" if nits else "glow-off-label"
            action = self.glowMenu.addAction(getMessage(name).format(nits))
            action.setCheckable(True)
            action.triggered.connect(lambda checked, nits=nits: glow.setGlow(self.window._syncplayClient, nits))
            self.glowChoices.append((nits, action))
        self.glowMenu.addSeparator()
        self.glowMenu.addAction(getMessage("glow-hdr-note")).setEnabled(False)
        menu.aboutToShow.connect(self.updateGlow)

    def updateGlow(self):
        """Looked up every time the menu opens, so Ctrl+G in the player shows here too."""
        client = self.window._syncplayClient
        supported = bool(client) and getattr(client._playerLauncher, "glowSupported", False)
        self.glowMenu.menuAction().setEnabled(supported)
        current = glow.getGlow(client) if supported else 0
        for nits, action in self.glowChoices:
            action.setChecked(nits == current)

    def makeNote(self, content, buttons):
        note = QtWidgets.QFrame()
        note.setObjectName("note")
        note.setVisible(False)
        layout = QtWidgets.QVBoxLayout(note)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.addWidget(content)
        row = QtWidgets.QHBoxLayout()
        for button in buttons:
            row.addWidget(button)
        row.addStretch(1)
        layout.addLayout(row)
        return note

    def makeLinkNote(self):
        window = self.window
        window.linkFrame = self.makeNote(window.linkLabel, (window.linkOpenButton, window.linkAlwaysButton, window.linkIgnoreButton))
        makeMain(window.linkOpenButton)
        return window.linkFrame

    def makeClosedNote(self):
        window = self.window
        window.openPlayerButton.setIcon(QtGui.QIcon())
        makeMain(window.openPlayerButton)
        window.closedFrame = self.makeNote(QtWidgets.QLabel(getMessage("player-closed-note")), (window.openPlayerButton,))
        return window.closedFrame

    def makeMiddle(self):
        window = self.window
        layout = QtWidgets.QVBoxLayout()
        layout.setContentsMargins(12, 10, 12, 12)
        layout.setSpacing(10)
        now = QtWidgets.QFrame()
        now.setObjectName("now")
        row = QtWidgets.QHBoxLayout(now)
        row.setContentsMargins(0, 0, 0, 10)
        window.nowTitle = ShortLabel()
        font = window.nowTitle.font()
        font.setBold(True)
        window.nowTitle.setFont(font)
        window.nowTitle.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Preferred)
        window.nowStatus = QtWidgets.QLabel()
        window.nowStatus.setObjectName("dim")
        row.addWidget(window.nowTitle, 1)
        row.addWidget(window.nowStatus)
        layout.addWidget(now)
        window.chatBox = QtWidgets.QTextBrowser()
        window.chatBox.setObjectName("chat")
        window.chatBox.document().setDocumentMargin(0)
        window.chatBox.document().setMaximumBlockCount(5000)
        layout.addWidget(window.chatBox, 1)
        layout.addWidget(window.playbackFrame)
        window.chatInput.setPlaceholderText(getMessage("chatinput-hint"))
        window.chatInput.setToolTip("")
        window.chatButton.hide()  # Enter sends
        window.chatFrame.setMaximumHeight(16777215)
        layout.addWidget(window.chatFrame)
        return layout

    def makeSide(self):
        window = self.window
        side = QtWidgets.QFrame()
        side.setObjectName("side")
        side.setFixedWidth(224)
        layout = QtWidgets.QVBoxLayout(side)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)
        row = QtWidgets.QHBoxLayout()
        window.roomTitle = ShortLabel()
        font = window.roomTitle.font()
        font.setBold(True)
        window.roomTitle.setFont(font)
        row.addWidget(window.roomTitle, 1)
        window.sslButton.setStyleSheet("padding: 0;")
        row.addWidget(window.sslButton)
        layout.addLayout(row)
        window.connectionLabel = QtWidgets.QLabel(getMessage("not-connected-note"))
        window.connectionLabel.setObjectName("error")
        window.connectionLabel.setWordWrap(True)
        window.connectionLabel.hide()
        layout.addWidget(window.connectionLabel)
        window.peopleList = QtWidgets.QListWidget()
        window.peopleList.setObjectName("people")
        window.peopleList.setItemDelegate(PeopleDelegate(self.colours, window.peopleList))
        window.peopleList.setSelectionMode(QtWidgets.QAbstractItemView.NoSelection)
        window.peopleList.setFocusPolicy(Qt.NoFocus)
        window.peopleList.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        layout.addWidget(window.peopleList, 1)
        layout.addWidget(window.autoplayFrame)
        window.autoplayFrame.setMaximumHeight(16777215)
        window.readyPushButton.setStyleSheet("")
        window.readyPushButton.setFont(window.font())
        layout.addWidget(window.readyPushButton)
        return side

    def makeLogWindow(self):
        window = self.window
        self.logWindow = QtWidgets.QDialog(window)
        self.logWindow.setWindowTitle(getMessage("log-window-title"))
        self.logWindow.resize(640, 420)
        layout = QtWidgets.QVBoxLayout(self.logWindow)
        layout.addWidget(window.outputbox)
        copy = QtWidgets.QPushButton(getMessage("log-copy-label"))
        copy.setAutoDefault(False)
        copy.clicked.connect(lambda: QtWidgets.QApplication.clipboard().setText(window.outputbox.toPlainText()))
        layout.addWidget(copy, 0, Qt.AlignLeft)

    def makeRoomsWindow(self):
        """Syncplay's own list of rooms and files, and the shared playlist, with all their right-click menus."""
        window = self.window
        self.roomsWindow = QtWidgets.QDialog(window)
        self.roomsWindow.setWindowTitle(getMessage("rooms-window-title"))
        self.roomsWindow.resize(720, 480)
        layout = QtWidgets.QVBoxLayout(self.roomsWindow)
        layout.addWidget(window.listFrame)
        window.roomFrame.setMaximumHeight(16777215)
        window.roomButton.setMinimumWidth(0)
        window.roomButton.setMaximumWidth(16777215)
        window.roomButton.setAutoDefault(False)

    def showLog(self):
        self.logWindow.show()
        self.logWindow.raise_()

    def showRooms(self):
        self.roomsWindow.show()
        self.roomsWindow.raise_()
        self.window.updateListGeometry()

    def addToChat(self, html):
        self.window.chatBox.append(html)

    def showChat(self, username, message):
        self.addToChat('<p style="margin: 5px 0;"><b>{}</b> <span style="color: {};">{}</span><br />{}</p>'.format(
            escape(username), self.colours["dim"], time.strftime("%H:%M"), escape(message)))

    def showEvent(self, message):
        self.addToChat('<p style="margin: 5px 0; color: {};">{}</p>'.format(self.colours["dim"], escape(message)))

    def showError(self, message):
        self.addToChat('<p style="margin: 5px 0; color: {};">{}</p>'.format(self.colours["error"], escape(message)))

    def updateReady(self):
        ready = self.window.readyPushButton.isChecked()
        self.window.readyPushButton.setIcon(QtGui.QIcon())
        self.window.readyPushButton.setText(getMessage("not-ready-button-label" if ready else "ready-button-label"))
        makeMain(self.window.readyPushButton, not ready)

    def updatePeople(self, currentUser, rooms):
        """Everyone in your room, you last. Someone who watches something else gets a second line that says what."""
        people = []
        for user in rooms.get(currentUser.room, []):
            if not user.username.strip():
                continue
            isMe = user.username == currentUser.username
            note = ""
            if user.file is None:
                status, ready = getMessage("person-no-video"), False
            else:
                ready = bool(user.isReady())
                status = "" if user.isReady() is None else getMessage("person-ready" if ready else "person-not-ready")
                if not isMe and not (currentUser.file and utils.sameFilename(user.file["name"], currentUser.file["name"])):
                    note = getTitle(user.file["name"])
            people.append((isMe, user.username, status, note, ready))
        people.sort(key=lambda person: (person[0], person[1].lower()))
        self.window.roomTitle.setText(currentUser.room or "")
        self.window.roomTitle.setToolTip(currentUser.room or "")
        if people == self._people:
            return
        self._people = people
        self.window.peopleList.clear()
        for isMe, name, status, note, ready in people:
            item = QtWidgets.QListWidgetItem()
            for role, value in enumerate((name, status, note, ready)):
                item.setData(Qt.UserRole + role, value)
            item.setData(Qt.AccessibleTextRole, "{}, {} {}".format(name, status, note))
            item.setToolTip(escape(note or name))
            self.window.peopleList.addItem(item)

    def updateNow(self):
        window, client = self.window, self.window._syncplayClient
        file_ = client.userlist.currentUser.file if client else None
        title, status = getMessage("no-video-title"), ""
        if file_:
            title = getTitle(file_["path"])
            if client._player:
                position = utils.formatTime(client.getPlayerPosition())
                status = getMessage("now-paused" if client.getPlayerPaused() else "now-playing").format(position)
        for label, text in ((window.nowTitle, title), (window.nowStatus, status)):
            if label.text() != text:
                label.setText(text)
                if label is window.nowTitle:
                    label.setToolTip(escape(text))
        window.connectionLabel.setVisible(bool(client) and not (client._protocol and client._protocol.logged))


class StartWindow(QtWidgets.QWidget):
    """Only a name and a room. Everything else is in Syncplay's own settings window, which also saves it."""

    def __init__(self, settings):
        super(StartWindow, self).__init__()
        self.settings = settings
        self.setObjectName("start")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setStyleSheet(getStyle(getColours()))
        self.setWindowTitle("Kinomate")
        self.setWindowIcon(settings.windowIcon())
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(5)

        self.error = QtWidgets.QLabel()
        self.error.setObjectName("error")
        self.error.setTextFormat(Qt.PlainText)
        self.error.setWordWrap(True)
        layout.addWidget(self.error)
        problem = str(settings.error or "").lstrip(constants.ERROR_MESSAGE_MARKER)
        if not problem and not settings.executablepathCombobox.currentText():
            problem = getMessage("start-no-player")
        self.error.setText(problem)
        self.error.setVisible(bool(problem))

        self.nameInput = QtWidgets.QLineEdit(settings.usernameTextbox.text())
        self.nameInput.setMaxLength(constants.MAX_USERNAME_LENGTH)
        self.roomInput = self.makeChoice(settings.roomsCombobox)
        self.hostInput = self.makeChoice(settings.hostCombobox)
        self.passwordInput = QtWidgets.QLineEdit(settings.storedPassword or "")
        self.passwordInput.setEchoMode(QtWidgets.QLineEdit.Password)
        self.addField(layout, "start-name-label", self.nameInput)
        self.addField(layout, "start-room-label", self.roomInput)
        self.joinButton = QtWidgets.QPushButton(getMessage("start-join-label"))
        makeMain(self.joinButton)
        self.joinButton.clicked.connect(self.join)
        layout.addSpacing(6)
        layout.addWidget(self.joinButton)
        layout.addSpacing(6)

        self.serverBox = QtWidgets.QWidget()
        serverLayout = QtWidgets.QVBoxLayout(self.serverBox)
        serverLayout.setContentsMargins(0, 0, 0, 6)
        serverLayout.setSpacing(5)
        self.addField(serverLayout, "start-server-label", self.hostInput)
        self.addField(serverLayout, "start-password-label", self.passwordInput)
        self.serverBox.hide()
        layout.addWidget(self.serverBox)
        row = QtWidgets.QHBoxLayout()
        self.serverLabel = ShortLabel()
        self.serverLabel.setObjectName("dim")
        self.changeButton = self.makeLink("start-change-label", self.showServer)
        row.addWidget(self.serverLabel, 1)
        row.addWidget(self.changeButton)
        row.addSpacing(8)
        row.addWidget(self.makeLink("start-settings-label", self.showSettings))
        layout.addLayout(row)

        self.nameInput.textChanged.connect(self.update_)
        self.roomInput.editTextChanged.connect(self.update_)
        self.hostInput.editTextChanged.connect(self.update_)
        for field in (self.nameInput, self.roomInput.lineEdit(), self.hostInput.lineEdit(), self.passwordInput):
            field.returnPressed.connect(self.join)
        self.update_()
        self.setFixedWidth(330)
        (self.roomInput if self.nameInput.text() else self.nameInput).setFocus()

    def makeChoice(self, original):
        choice = QtWidgets.QComboBox()
        choice.setEditable(True)
        choice.addItems([original.itemText(number) for number in range(original.count())])
        choice.completer().setCaseSensitivity(Qt.CaseSensitive)
        choice.setEditText(original.currentText())
        return choice

    def addField(self, layout, name, field):
        label = QtWidgets.QLabel(getMessage(name))
        label.setObjectName("dim")
        label.setBuddy(field)
        layout.addWidget(label)
        layout.addWidget(field)
        layout.addSpacing(5)

    def makeLink(self, name, action):
        link = QtWidgets.QPushButton(getMessage(name))
        link.setObjectName("link")
        link.setCursor(Qt.PointingHandCursor)
        link.clicked.connect(action)
        return link

    def update_(self):
        host = self.hostInput.currentText().strip()
        self.serverLabel.setText("" if self.serverBox.isVisibleTo(self) else getMessage("start-server-line").format(host))
        self.joinButton.setEnabled(bool(self.nameInput.text().strip() and self.roomInput.currentText().strip() and host))

    def showServer(self):
        self.serverBox.show()
        self.changeButton.hide()
        self.update_()
        self.adjustSize()

    def hand_over(self):
        """The settings window keeps and saves everything, so give it what was typed here."""
        self.settings.storedPassword = self.passwordInput.text()
        self.settings.usernameTextbox.setText(self.nameInput.text().strip())
        self.settings.roomsCombobox.setEditText(self.roomInput.currentText().strip())
        self.settings.hostCombobox.setEditText(self.hostInput.currentText().strip())
        self.settings.updatePasswordVisibilty()

    def join(self):
        if not self.joinButton.isEnabled():
            return
        self.hand_over()
        self.hide()
        self.settings._saveDataAndLeave(not self.settings.config["noStore"])

    def showSettings(self):
        self.hand_over()
        self.settings.show()
        self.hide()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()

    def closeEvent(self, event):
        self.settings.close()  # The same as closing the settings window: stops the program
