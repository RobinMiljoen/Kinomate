#!/usr/bin/env python3
"""Try Kinomate without a real friend:  python3 tests/try-friend.py "link"

Opens Kinomate (click Join) in a test room, with a pretend friend called Sam who puts in your link and says in the chat what to do.
Everything stays on this PC: it uses its own small server, and a copy of your settings, so nothing of yours changes.
"""
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
link = sys.argv[1] if len(sys.argv) > 1 else input("Link for the pretend friend to share: ").strip()
if not re.match(r"https?://\S+$", link):
    sys.exit("That is not a link. It starts with http:// or https://.")

folder = tempfile.mkdtemp(prefix="kinomate-try-")
os.makedirs(folder + "/media")
os.makedirs(folder + "/config")
subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=1280x720:r=24:d=60", "-f", "lavfi", "-i", "sine=d=60:f=300",
                "-af", "volume=0.05", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", folder + "/media/clip2.mkv"], check=True)

config = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
with open(config + "/kinomate.ini", encoding="utf-8-sig") as file:
    settings = re.sub(r"(?mi)^forceguiprompt *=.*$", "forceguiprompt = False", file.read())
with open(folder + "/config/kinomate.ini", "w", encoding="utf-8") as file:
    file.write(settings)

with socket.socket() as free:
    free.bind(("127.0.0.1", 0))
    port = str(free.getsockname()[1])
environment = dict(os.environ, S=folder)
quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
running = [subprocess.Popen([sys.executable, ROOT + "/syncplayServer.py", "--port", port, "--ipv4-only"], **quiet),
           subprocess.Popen([sys.executable, HERE + "/web.py"], env=environment, **quiet)]
log = folder + "/friend.log"


def waitFor(text, seconds, since=0):
    """Wait until the friend sees this happen. False if it takes too long, or if Kinomate was closed."""
    end = time.time() + seconds
    while time.time() < end and app.poll() is None:
        with open(log, encoding="utf-8") as file:
            if re.search(text, file.read()[since:]):
                return True
        time.sleep(0.3)
    return False


def do(command, wait=0.0):
    if app.poll() is None:
        friend.stdin.write(command + "\n")
        friend.stdin.flush()
        time.sleep(wait)


def seen():
    return os.path.getsize(log)


try:
    time.sleep(1.5)
    friend = subprocess.Popen([sys.executable, HERE + "/friend.py", port, "test", log, "Sam"], stdin=subprocess.PIPE, text=True, **quiet)
    running.append(friend)
    time.sleep(1)
    app = subprocess.Popen([sys.executable, ROOT + "/syncplayClient.py", "-a", "127.0.0.1:" + port, "-n", "You", "-r", "test", "--no-store"],
                           env=dict(os.environ, XDG_CONFIG_HOME=folder + "/config", MPV_HOME=config + "/mpv"),
                           stdout=open(folder + "/kinomate.log", "w"), stderr=subprocess.STDOUT)
    if waitFor(r'"You"', 600):
        time.sleep(4)
        do("say Hi! I am a pretend friend, this is only a test on your own PC. In 5 seconds I put in your link.", 5)
        start = seen()
        do("file {} 1400".format(link))
        do("list " + link, 3)
        do("say That was it. Did it open by itself? Click I'm ready when you see it, then I press play.")
        if waitFor(r'"You", "isReady": true', 600, start):
            do("say Here we go.", 1)
            do("play", 25)
            do("pause", 1)
            do("say I paused it. It should have stopped on your side. I go on in 6 seconds.", 6)
            do("play", 15)
            do("say Now I put in a link from a site you never allowed. It should ask you first.", 4)
            start = seen()
            unknown = "http://localhost:21470/0123456789abcdef0123456789abcdef01234567/0"
            do("file {} 60".format(unknown))
            do("list {} {}".format(link, unknown), 2)
            if waitFor(r'"You": \{.*"file": \{.*localhost', 600, start):
                do("say You opened it, that is my test picture. That was everything. Now try things yourself, or close the window to stop.")
    app.wait()
finally:
    for program in running:
        program.terminate()
        program.wait()
    shutil.rmtree(folder, ignore_errors=True)
