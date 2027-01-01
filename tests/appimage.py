"""Runs a Linux download with a real mpv and a pretend friend: python tests/appimage.py <SyncBloom-Linux.AppImage> [inside]
For the Flatpak: flatpak run --filesystem=$PWD --command=python3 io.github.robinmiljoen.SyncBloom tests/appimage.py /app/bin/syncbloom [inside]
No window and no sound. Your own settings are not touched. With "inside" it needs a screen, and the video must be in the window."""
import glob
import json
import os
import re
import signal
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
app = os.path.abspath(sys.argv[1])
inside = "inside" in sys.argv[2:]
work = tempfile.mkdtemp(prefix="syncbloom-appimage-")
bad = []
flatpak = os.environ.get("FLATPAK_ID")


def ok(what, right, note=""):
    print("ok  " if right else "FAIL", what, note, flush=True)
    if not right:
        bad.append(what)


def until(check, seconds):
    end = time.time() + seconds
    while time.time() < end and not check():
        time.sleep(0.2)
    return check()


def log():
    with open(work + "/friend.log", encoding="utf-8") as file:
        return file.read()


def tell(command):
    friend.stdin.write(command + "\n")
    friend.stdin.flush()


def mpv(name):
    paths = glob.glob(work + "/run/syncplay-*/mpv-socket*")
    if not paths:
        return None
    with socket.socket(socket.AF_UNIX) as connection:
        connection.connect(paths[0])
        connection.sendall(json.dumps({"command": ["get_property", name], "request_id": 77}).encode() + b"\n")
        for line in connection.makefile():
            if json.loads(line).get("request_id") == 77:
                return json.loads(line).get("data")


for folder in ["run", "config", "data"] + (["run/app", "run/app/" + flatpak] if flatpak else []):
    os.makedirs(work + "/" + folder, mode=0o700)
with open(work + "/config/syncbloom.ini", "w", encoding="utf-8") as file:
    file.write("[client_settings]\nforceguiprompt = False\n[general]\nlanguage = en\ncheckforupdatesautomatically = False\n")
subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=320x180:r=24:d=180", "-c:v", "libx264", "-preset", "ultrafast", work + "/clip.mkv"], check=True)
server = subprocess.Popen([sys.executable, os.path.dirname(HERE) + "/syncplayServer.py", "--port", "19170", "--ipv4-only"], stdout=subprocess.DEVNULL)
time.sleep(2)
friend = subprocess.Popen([sys.executable, HERE + "/friend.py", "19170", "room", work + "/friend.log", "Sam"], stdin=subprocess.PIPE, text=True)
assert until(lambda: os.path.isfile(work + "/friend.log") and "hello" in log(), 15), "The pretend friend did not get in the room"
environment = dict(os.environ, HOME=work, XDG_CONFIG_HOME=work + "/config", XDG_DATA_HOME=work + "/data", XDG_RUNTIME_DIR=work + "/run", LANG="C.UTF-8", **({} if inside else {"QT_QPA_PLATFORM": "offscreen"}))
with open(work + "/app.log", "w") as output:
    syncbloom = subprocess.Popen([app, "-a", "127.0.0.1:19170", "-n", "You", "-r", "room", work + "/clip.mkv", "--"] + ([] if inside else ["--vo=null"]) + ["--ao=null"],
                                env=environment, stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
try:
    ok("starts, and opens the video in the room", until(lambda: re.search(r'"You": \{.*"file": \{.*clip\.mkv', log()), 30))
    players = [int(line) for line in subprocess.run(["pgrep", "-g", str(syncbloom.pid), "-x", "mpv"], capture_output=True, text=True).stdout.split()]
    if inside:
        ok("the video is inside the window", until(lambda: mpv("current-vo") == "libmpv", 10) and not players, (mpv("current-vo"), players))
    else:
        ok("one mpv", len(players) == 1, players)
    if players:
        with open("/proc/%d/environ" % players[0], "rb") as file:
            ok("the player gets the computer's own libraries", b"/_internal" not in file.read())
    if not flatpak:
        with open("/proc/%d/environ" % syncbloom.pid, "rb") as file:
            settings = dict(line.split(b"=", 1) for line in file.read().split(b"\0") if b"=" in line)
        program = os.readlink("/proc/%d/exe" % syncbloom.pid)
        ok("the Update button can find the AppImage", os.path.realpath(settings.get(b"APPIMAGE", b"").decode()) == os.path.realpath(app)
           and program.startswith(os.path.realpath(settings.get(b"APPDIR", b"/none").decode()) + "/"), program)
    tell("play")
    time.sleep(4)
    ok("plays along", (mpv("time-pos") or 0) > 2, mpv("time-pos"))
    tell("seek 60")
    ok("follows a jump", until(lambda: (mpv("time-pos") or 0) > 60, 6), mpv("time-pos"))
    tell("pause")
    ok("follows a pause", until(lambda: mpv("pause") is True, 6))
    for player in players:
        os.kill(player, signal.SIGTERM)
    time.sleep(2)
    ok("still in the room" if inside else "closing the player keeps you in the room", syncbloom.poll() is None)
finally:
    os.killpg(syncbloom.pid, signal.SIGTERM)
    friend.kill()
    server.kill()
with open(work + "/app.log", encoding="utf-8") as file:
    text = file.read()
ok("no errors", "Traceback" not in text and "FAIL" not in text, text[-1500:] if "Traceback" in text else "")
print("Logs are in", work)
sys.exit(bool(bad))
