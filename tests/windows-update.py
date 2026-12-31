"""The last part of an update on Windows, with the real installer: python tests/windows-update.py <Kinomate-Setup.exe> <folder of the installed Kinomate>
Used by .github/workflows/kinomate.yml. The part before that, finding and downloading, is in tests/update.py."""
import os
import subprocess
import sys
import time

setup, folder = os.path.abspath(sys.argv[1]), sys.argv[2]
marker = os.path.join(folder, "licences", "NOTICE.md")
bad = []


def ok(what, right):
    print("ok  " if right else "FAIL", what, flush=True)
    if not right:
        bad.append(what)


def until(check, seconds):
    end = time.time() + seconds
    while time.time() < end and not check():
        time.sleep(0.5)
    return check()


def isRunning():
    return "Kinomate.exe" in subprocess.run(["tasklist", "/FI", "IMAGENAME eq Kinomate.exe", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout


os.remove(marker)  # Comes back when the installer has really done its work
# This one plays the old Kinomate: it starts the installer, and needs 8 seconds to close
code = "import sys, time; sys.path.insert(0, sys.argv[1]); from syncplay import updater; updater.startInstaller(sys.argv[2]); time.sleep(8)"
old = subprocess.Popen([sys.executable, "-c", code, os.path.dirname(os.path.dirname(os.path.abspath(__file__))), setup])
time.sleep(6)
ok("the installer waits until Kinomate is closed", old.poll() is None and not os.path.exists(marker) and not isRunning())
ok("nothing went wrong in the old one", old.wait(30) == 0)
ok("then it installs", until(lambda: os.path.exists(marker), 120))
ok("and starts the new Kinomate", until(isRunning, 60))
time.sleep(3)
ok("which stays open", isRunning())
subprocess.run(["taskkill", "/F", "/IM", "Kinomate.exe"], capture_output=True)
sys.exit(bool(bad))
