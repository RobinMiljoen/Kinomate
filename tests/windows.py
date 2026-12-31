"""Clicks through the installed SyncBloom on Windows, with its own mpv and a pretend friend:
python tests/windows.py <SyncBloom.exe> <folder for pictures and logs>       Used by .github/workflows/syncbloom.yml"""
import glob
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import winreg

import imageio_ffmpeg
import win32clipboard
import win32con
import win32gui
from PIL import ImageGrab
from pywinauto import Application, Desktop

EXE, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PORT = "18999"
LINK = "http://127.0.0.1:11470/0123456789abcdef0123456789abcdef01234567/"
UNKNOWN = "http://localhost:11470/0123456789abcdef0123456789abcdef01234567/0"
os.makedirs(OUT + "/media", exist_ok=True)
os.makedirs(OUT + "/appdata", exist_ok=True)
bad = []
start = time.time()


def ok(what, right, note=""):
    print("%6.1f %s %s %s" % (time.time() - start, "ok  " if right else "FAIL", what, note), flush=True)
    if not right:
        bad.append(what)
        picture("fail-%d" % len(bad))


def picture(name):
    ImageGrab.grab().save("%s/%s.png" % (OUT, name))


def until(check, seconds=15):
    end = time.time() + seconds
    while time.time() < end:
        result = check()
        if result:
            return result
        time.sleep(0.25)
    return check()


def running(name):
    lines = subprocess.run(["tasklist", "/FI", "IMAGENAME eq " + name, "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout.splitlines()
    return [int(line.split('","')[1]) for line in lines if line.startswith('"')]


def friendLog():
    with open(OUT + "/friend.log", encoding="utf-8") as file:
        return file.read()


def friend(command):
    friendProcess.stdin.write(command + "\n")
    friendProcess.stdin.flush()


def friendPosition():
    before = len(friendLog())
    friend("pos")
    until(lambda: "POS " in friendLog()[before:], 3)
    return float(re.findall(r"POS ([\d.]+)", friendLog()[before:])[-1])


def mpv(name):
    """Ask SyncBloom's mpv itself, on its own connection."""
    pipes = [pipe for pipe in os.listdir("\\\\.\\pipe\\") if pipe.startswith("syncplay-mpv-")]
    if not pipes:
        return None
    for _ in range(20):
        try:
            with open("\\\\.\\pipe\\" + pipes[0], "r+b", buffering=0) as pipe:
                pipe.write(json.dumps({"command": ["get_property", name], "request_id": 77}).encode() + b"\n")
                data = b""
                while True:
                    data += pipe.read(4096)
                    for line in data.split(b"\n")[:-1]:
                        answer = json.loads(line)
                        if answer.get("request_id") == 77:
                            return answer.get("data")
        except OSError:
            time.sleep(0.2)
    return None


def window(process):
    app = Application(backend="uia").connect(process=process.pid, timeout=20)
    return app


def element(app, kind, name, seconds=8):
    """A button or field in one of SyncBloom's own windows, by the text a person sees."""
    def look():
        for top in app.windows():
            for found in top.descendants(control_type=kind) + (top.descendants(control_type="CheckBox") if kind == "Button" else []):
                if re.fullmatch(name, found.window_text().replace("&", "")) and found.is_visible():
                    return found
    return until(look, seconds)


def click(app, name, seconds=8):
    found = element(app, "Button", name, seconds)
    if not found:
        ok("there is a button " + name, False)
        return False
    if found.element_info.control_type == "CheckBox":  # I'm ready stays pressed, Windows calls that a CheckBox
        found.toggle()
    else:
        found.invoke()
    return True


def texts(app):
    result = []
    for top in app.windows():
        for found in top.descendants():
            if found.is_visible():
                result.append(found.window_text())
                if found.element_info.control_type in ("Edit", "Document"):
                    try:
                        result.append(found.iface_text.DocumentRange.GetText(-1))
                    except Exception as error:  # Not every field has this, the test that needs the text then fails
                        result.append("no text: %r" % error)
    return "\n".join(result)


def clipboard(text):
    win32clipboard.OpenClipboard()
    win32clipboard.EmptyClipboard()
    win32clipboard.SetClipboardText(text, win32con.CF_UNICODETEXT)
    win32clipboard.CloseClipboard()


def closeWindow(process):
    """The cross in the corner."""
    def close(handle, _):
        import win32process
        if win32gui.IsWindowVisible(handle) and win32process.GetWindowThreadProcessId(handle)[1] == process.pid:
            win32gui.PostMessage(handle, win32con.WM_CLOSE, 0, 0)
    win32gui.EnumWindows(close, None)


def begin(*arguments, appdata="appdata"):
    if appdata is None:
        return subprocess.Popen([EXE, *arguments])
    os.makedirs(OUT + "/" + appdata, exist_ok=True)
    return subprocess.Popen([EXE, *arguments], env=dict(os.environ, APPDATA=OUT + "\\" + appdata))


def enter(app):
    """Past the start window, to the room."""
    if element(app, "Button", "Join", 15):
        click(app, "Join")
    return element(app, "Button", "I'm ready", 20)


def status(app):
    """What SyncBloom says about the video: playing or not, and the second it is at."""
    found = re.search(r"(Playing|Paused)\D*(\d+):(\d\d)", texts(app))
    return (found[1], int(found[2]) * 60 + int(found[3])) if found else (None, -1)


ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
subprocess.run([ffmpeg, "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=640x360:r=24:d=180", "-f", "lavfi", "-i", "sine=d=180",
                "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", OUT + "/media/clip2.mkv"], check=True)
helpers = [subprocess.Popen([sys.executable, ROOT + "/syncplayServer.py", "--port", PORT, "--ipv4-only"], stdout=subprocess.DEVNULL),
           subprocess.Popen([sys.executable, HERE + "/web.py"], env=dict(os.environ, S=OUT, WEBPORT="11470"))]
time.sleep(4)
friendProcess = subprocess.Popen([sys.executable, HERE + "/friend.py", PORT, "test", OUT + "/friend.log", "Sam"], stdin=subprocess.PIPE, text=True)
helpers.append(friendProcess)
syncbloom = None
try:
    os.makedirs(OUT + "/appdata/mpv", exist_ok=True)
    with open(OUT + "/appdata/mpv/mpv.conf", "w", encoding="utf-8") as file:
        file.write("ao=null\n")  # This Windows has no sound card
    syncbloom = begin("-a", "127.0.0.1:" + PORT)
    app = window(syncbloom)
    join = element(app, "Button", "Join", 20)
    time.sleep(1)
    picture("1-start")
    ok("the start window opens, and knows its own mpv", bool(join) and "mpv was not found" not in texts(app))
    fields = [found for top in app.windows() for found in top.descendants(control_type="Edit") if found.is_visible()]
    fields[0].set_edit_text("You")
    fields[1].set_edit_text("test")
    until(lambda: join.is_enabled(), 5)
    join.invoke()
    joined = until(lambda: '"You"' in friendLog(), 25)
    ok("joins the room", joined)
    if not joined:
        raise SystemExit("Nothing after this can work without being in the room")
    ok("its own mpv opens", until(lambda: running("mpv.exe"), 15))
    path = subprocess.run(["powershell", "-NoProfile", "(Get-Process mpv).Path"], capture_output=True, text=True).stdout.strip()
    ok("and it is the one from the installer", path.lower().startswith(os.path.dirname(EXE).lower()), path)
    time.sleep(3)

    friend("file " + LINK + "0 180")
    friend("list " + LINK + "0")
    ok("a friend's Stremio link opens by itself", until(lambda: re.search(r'"You": \{[^\n]*"file": \{[^\n]*11470', friendLog()), 20))
    click(app, "I'm ready")
    ok("the friend sees that you are ready", until(lambda: re.search(r'"You", "isReady": true', friendLog()), 8))
    time.sleep(3)  # A new video first goes to 0:00 for everyone. A person does not press play in that same second
    friend("play")
    time.sleep(5)
    mine, theirs = mpv("time-pos"), friendPosition()
    picture("2-playing")
    ok("plays together", mine is not None and mpv("pause") is False and abs(mine - theirs) < 1.5 and mine > 2, "me %s, friend %s" % (mine, theirs))
    friend("seek 60")
    time.sleep(4)
    mine, theirs = mpv("time-pos"), friendPosition()
    ok("follows a jump", mine is not None and mine > 60 and abs(mine - theirs) < 1.5, "me %s, friend %s" % (mine, theirs))
    friend("pause")
    ok("follows a pause", until(lambda: mpv("pause") is True, 6))
    friend("play")
    time.sleep(1)

    # The video is in SyncBloom's own window, and that window gets the mouse and the keys
    from pywinauto import keyboard, mouse
    import win32process
    ours = []
    win32gui.EnumWindows(lambda handle, _: ours.append(handle) if win32gui.IsWindowVisible(handle) and win32gui.GetWindowText(handle).startswith("SyncBloom") else None, None)
    inside = []
    if ours:
        win32gui.EnumChildWindows(ours[0], lambda handle, _: inside.append(handle) if win32process.GetWindowThreadProcessId(handle)[1] in running("mpv.exe") else None, None)
    ok("the video is inside the window", bool(inside), "%s %s" % (ours, inside))
    if inside:
        left, top, right, bottom = win32gui.GetWindowRect(inside[0])
        ok("and fills its place", right - left > 300 and bottom - top > 200, "%d x %d" % (right - left, bottom - top))
        place = ((left + right) // 2, (top + bottom) // 2)
        mouse.click(coords=place)
        time.sleep(1)
        keyboard.send_keys("{SPACE}")
        ok("the space bar pauses after a click", until(lambda: mpv("pause") is True, 6))
        time.sleep(1)
        keyboard.send_keys("{SPACE}")
        ok("and plays again", until(lambda: mpv("pause") is False, 6))
        mouse.double_click(coords=place)
        time.sleep(3)
        picture("2-full-screen")
        left, top, right, bottom = win32gui.GetWindowRect(inside[0])
        ok("a double click fills the screen", (right - left, bottom - top) == ImageGrab.grab().size, "%d x %d of %s" % (right - left, bottom - top, ImageGrab.grab().size))
        keyboard.send_keys("{ESC}")
        time.sleep(2)
        picture("2-small-again")
        ok("Escape goes back", win32gui.GetWindowRect(inside[0])[2] - win32gui.GetWindowRect(inside[0])[0] < right - left)

    for process in running("mpv.exe"):
        subprocess.run(["taskkill", "/F", "/PID", str(process)], capture_output=True)
    again = element(app, "Button", "Open the video again", 8)
    picture("3-closed")
    ok("closing the player keeps you in the room", bool(again) and syncbloom.poll() is None)
    if again:
        again.invoke()
    clicked = time.time()
    until(lambda: (mpv("time-pos") or 0) > 60, 30)  # Slow here, this Windows has no graphics card: see "mpv alone" below
    print("       opening again took %.1f s" % (time.time() - clicked), flush=True)
    time.sleep(4)
    mine, theirs = mpv("time-pos"), friendPosition()
    ok("opening it again goes to the friend's place", mine is not None and abs(mine - theirs) < 1.5 and theirs > 60, "me %s, friend %s" % (mine, theirs))

    friend("list " + LINK + "0 " + UNKNOWN)
    asks = element(app, "Button", "Play", 8)
    picture("4-asks")
    ok("a link from an unknown site asks first", bool(asks) and "Sam wants to play a video from localhost" in texts(app))
    if asks:
        asks.invoke()
    ok("and opens after Play", until(lambda: re.search(r'"You": \{[^\n]*"file": \{[^\n]*localhost:11470', friendLog()), 15))

    clipboard(LINK + "1")
    click(app, "Paste")
    ok("a pasted link opens for everyone", until(lambda: re.search(r'"user": "You", "files": \[[^\n]*4567/1"', friendLog()), 15))
    time.sleep(4)
    position = mpv("time-pos")
    ok("a new video starts at 0:00, paused", position is not None and position < 1 and mpv("pause") is True, str(position))
    # Without a click on the video first: Paste must have given the keys to the video
    size = lambda: (lambda box: (box[2] - box[0], box[3] - box[1]))(win32gui.GetWindowRect(ours[0]))
    small = size()
    for key in ("f", "{F11}"):
        keyboard.send_keys(key)
        ok(key + " fills the screen after Paste", until(lambda: size() == ImageGrab.grab().size, 6), "%s of %s" % (size(), ImageGrab.grab().size))
        keyboard.send_keys("{ESC}")
        ok("and Escape goes back", until(lambda: size() == small, 6), "%s, was %s" % (size(), small))
    keyboard.send_keys("{SPACE}")
    ok("the space bar plays after Paste", until(lambda: mpv("pause") is False, 6))
    keyboard.send_keys("{SPACE}")
    ok("and pauses", until(lambda: mpv("pause") is True, 6))
    friend("say hello from Sam")
    time.sleep(1)
    everything = texts(app)
    ok("chat arrives", "hello from Sam" in everything)
    picture("5-chat")

    # Another app opens a video: Windows starts a second SyncBloom, that gives the link to this one
    win32gui.ShowWindow(ours[0], win32con.SW_MINIMIZE)
    time.sleep(1)
    before, real = len(friendLog()), os.environ["APPDATA"]
    os.environ["APPDATA"] = OUT + "\\appdata"  # The second one must have the same settings as this one
    os.startfile("syncbloom://play?link=" + urllib.parse.quote(LINK + "0", safe=""))
    os.environ["APPDATA"] = real
    ok("which is not minimized any more", until(lambda: not win32gui.IsIconic(ours[0]), 5))
    asks = element(app, "Button", "Play", 25)
    ok("a link from another app asks first", bool(asks) and "Another app wants to play a video from Stremio" in texts(app))
    if asks:
        asks.invoke()
    ok("and Play opens it for everyone", until(lambda: re.search(r'"You": \{[^\n]*"file": \{"name": "http://127[^\n]*4567/0"', friendLog()[before:]), 25))
    ok("in the window that was open", until(lambda: len(running("SyncBloom.exe")) == 1, 10) and syncbloom.poll() is None, str(running("SyncBloom.exe")))
    picture("5-other-app")

    # YouTube: one click gets yt-dlp from its makers, for real. The video itself is not tested, YouTube often refuses computers like this one
    clipboard("https://www.youtube.com/watch?v=aqz-KE-bpKQ")
    click(app, "Paste")
    get = element(app, "Button", "Get yt-dlp", 30)
    picture("5-youtube")
    ok("a YouTube link offers to get yt-dlp", bool(get))
    program = os.path.join(os.environ["LOCALAPPDATA"], "SyncBloom", "programs", "yt-dlp.exe")
    for _ in range(3):  # GitHub answers only so many questions an hour, and this address is shared with others
        if not get:
            break
        get.invoke()
        if until(lambda: os.path.isfile(program), 90):
            break
        get = element(app, "Button", "Get yt-dlp", 20)
    works = os.path.isfile(program) and subprocess.run([program, "--ignore-config", "--version"], capture_output=True, text=True).stdout.strip()
    ok("one click gets it, and it works", bool(works), str(works))
    ok("and the bar is gone", until(lambda: element(app, "Button", "Get yt-dlp", 1) is None, 10))

    closeWindow(syncbloom)
    ended = until(lambda: syncbloom.poll() is not None, 15)
    ok("closing the window ends it without a crash", ended and syncbloom.returncode == 0, "exit code %s" % syncbloom.returncode)
    ok("and takes mpv along", until(lambda: not running("mpv.exe"), 8))
    settings = OUT + "/appdata/syncbloom.ini"
    ok("settings are saved", os.path.isfile(settings) and "name = You" in open(settings, encoding="utf-8-sig").read())

    for _ in range(3):
        began = time.time()
        alone = subprocess.Popen([path, "--idle=yes", "--force-window=yes", "--input-ipc-server=syncbloom-alone"])
        until(lambda: "syncbloom-alone" in os.listdir("\\\\.\\pipe\\"), 30)
        print("       mpv alone, without SyncBloom, needs %.1f s to start" % (time.time() - began), flush=True)
        alone.kill()
        alone.wait()

    # The real server, for a moment, with a made-up name and room: is the connection encrypted?
    room = "syncbloom-test-%d" % int(time.time())
    syncbloom = begin("-a", "syncplay.pl:8997", "-n", room, "-r", room, "--no-store", OUT + "\\media\\clip2.mkv")
    app = window(syncbloom)
    if enter(app):
        time.sleep(6)
        picture("6-server")
        log = texts(app)
        ok("no sign of an unencrypted connection", "TLS" not in log and "encrypt" not in log.lower())
    else:
        ok("the room window opens with a file", False)
    closeWindow(syncbloom)
    ended = until(lambda: syncbloom.poll() is not None, 15)
    ok("closes without a crash again", ended and syncbloom.returncode == 0, "exit code %s" % syncbloom.returncode)

    # Someone who already uses VLC. Installed only now, so the part above was a PC without a known player.
    print(subprocess.run("choco install vlc -y --no-progress", shell=True, capture_output=True, text=True).stdout[-300:], flush=True)
    # Windows does not let a program change what opens .mkv, so the choice is tested with an ending of our own
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, "Software\\Classes\\.syncbloomtest") as key:
        winreg.SetValueEx(key, "", 0, winreg.REG_SZ, "VLC.mkv")
    sys.path.insert(0, ROOT)
    from syncplay.players import defaultPlayer
    from syncplay.players.playerFactory import PlayerFactory
    defaultPlayer.ENDINGS = (".syncbloomtest",)
    vlc = PlayerFactory().getPlayerPathForNewPerson() or ""
    ok("VLC user: SyncBloom finds the VLC that opens their videos", vlc.lower().endswith("vlc.exe"), vlc)
    real = os.environ["APPDATA"]  # VLC always uses the real folder
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise SystemExit("The VLC part changes your own VLC settings, so it only runs at GitHub")
    os.makedirs(real + "/vlc", exist_ok=True)
    with open(real + "/vlc/vlcrc", "w", encoding="utf-8") as file:
        file.write("[qt]\nqt-privacy-ask=0\n[core]\naout=adummy\n")  # Someone who uses VLC has answered that question before
    others = subprocess.Popen([sys.executable, HERE + "/friend.py", PORT, "vlc", OUT + "/friend-vlc.log", "Sam"], stdin=subprocess.PIPE, text=True)
    helpers.append(others)

    def tell(command):
        others.stdin.write(command + "\n")
        others.stdin.flush()

    syncbloom = begin("-a", "127.0.0.1:" + PORT, "-n", "You", "-r", "vlc", "--player-path", vlc, OUT + "\\media\\clip2.mkv", appdata=None)
    app = window(syncbloom)
    ok("VLC user: the room opens", enter(app))
    ok("VLC user: VLC opens", until(lambda: running("vlc.exe"), 15) and not running("mpv.exe"))
    click(app, "I'm ready")
    time.sleep(3)
    tell("play")
    time.sleep(6)
    picture("7-vlc")
    state, second = status(app)
    ok("VLC user: plays along", state == "Playing" and second >= 3, "%s %s" % (state, second))
    for place in (120, 10, 60):  # More than once: VLC was sometimes too slow, and then pulled everyone back
        tell("seek %d" % place)
        time.sleep(5)
        state, second = status(app)
        ok("VLC user: follows a jump to %d" % place, state == "Playing" and place + 2 <= second <= place + 8, "%s %s" % (state, second))
    tell("pause")
    ok("VLC user: follows a pause", until(lambda: status(app)[0] == "Paused", 6))
    for process in running("vlc.exe"):
        subprocess.run(["taskkill", "/F", "/PID", str(process)], capture_output=True)
    again = element(app, "Button", "Open the video again", 12)
    ok("VLC user: closing VLC keeps you in the room", bool(again) and syncbloom.poll() is None)
    if again:
        again.invoke()
        time.sleep(10)
        state, second = status(app)
        ok("VLC user: opening it again goes to the friend's place", state == "Paused" and 62 <= second <= 72, "%s %s" % (state, second))
    picture("8-vlc-end")
    closeWindow(syncbloom)
    ended = until(lambda: syncbloom.poll() is not None, 15)
    ok("VLC user: closes without a crash", ended and syncbloom.returncode == 0, "exit code %s" % syncbloom.returncode)
    errors = glob.glob(OUT + "/appdata*/syncbloom-errors.log") + glob.glob(real + "/syncbloom-errors.log")
    ok("no errors were written down", not errors, open(errors[0], encoding="utf-8").read()[-3000:] if errors else "")
finally:
    for process in helpers + ([syncbloom] if syncbloom and syncbloom.poll() is None else []):
        process.kill()
print("RESULT", "FAIL: %s" % bad if bad else "all right")
sys.exit(bool(bad))
