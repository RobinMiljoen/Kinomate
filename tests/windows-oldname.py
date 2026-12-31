"""Someone with Kinomate 0.7, our old name, clicks Update: python tests/windows-oldname.py <old Kinomate-Setup.exe> <new SyncBloom-Setup.exe>
Used by .github/workflows/syncbloom.yml, on a computer that has neither installed."""
import os
import subprocess
import sys
import time
import winreg

old, new = (os.path.abspath(path) for path in sys.argv[1:3])
folder = os.path.join(os.environ["LOCALAPPDATA"], "Programs", "Kinomate")  # The update stays in the same folder
menu = os.path.join(os.environ["APPDATA"], "Microsoft", "Windows", "Start Menu", "Programs")
desktop = os.path.join(os.environ["USERPROFILE"], "Desktop")
settings = os.path.join(os.environ["APPDATA"], "kinomate.ini"), os.path.join(os.environ["APPDATA"], "syncbloom.ini")
bad = []


def ok(what, right, more=""):
    print("ok  " if right else "FAIL", "old name:", what, "" if right else more, flush=True)
    if not right:
        bad.append(what)


def until(check, seconds):
    end = time.time() + seconds
    while time.time() < end and not check():
        time.sleep(0.5)
    return check()


def isRunning(name):
    return name in subprocess.run(["tasklist", "/FI", "IMAGENAME eq " + name, "/FO", "CSV", "/NH"], capture_output=True, text=True, timeout=30).stdout


def opens(word):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Software\\Classes\\" + word + "\\shell\\open\\command") as key:
        return winreg.QueryValueEx(key, "")[0]


for path in settings:
    if os.path.exists(path):  # Of an earlier test on this computer
        os.remove(path)
subprocess.run([old, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/TASKS=desktopicon"], timeout=300, check=True)
ok("Kinomate is installed", os.path.exists(folder + "\\Kinomate.exe") and os.path.exists(menu + "\\Kinomate.lnk"))
with open(settings[0], "w", encoding="utf-8") as file:
    file.write("[client_settings]\nname = Old friend\nroom = film night\n[general]\nlanguage = en\ncheckforupdatesautomatically = False\n")
# This one plays Kinomate 0.7: it says that it is closing in its own words, starts the installer, and needs 8 seconds to close
code = """import ctypes, subprocess, sys, time
ctypes.WinDLL("kernel32").CreateMutexW(None, False, "Kinomate-is-closing")
subprocess.Popen([sys.argv[1], "/SILENT", "/NORESTART", "/NOCANCEL", "/UPDATE=1"])
time.sleep(8)"""
playing = subprocess.Popen([sys.executable, "-c", code, new])
time.sleep(6)
ok("the installer waits until Kinomate is closed", playing.poll() is None and not os.path.exists(folder + "\\SyncBloom.exe"))
ok("then it installs and starts SyncBloom", until(lambda: isRunning("SyncBloom.exe"), 180))
ok("Kinomate is gone, also from the menu and the desktop", not any(os.path.exists(path) for path in (folder + "\\Kinomate.exe", menu + "\\Kinomate.lnk", desktop + "\\Kinomate.lnk")))
ok("SyncBloom is in the menu and on the desktop", os.path.exists(menu + "\\SyncBloom.lnk") and os.path.exists(desktop + "\\SyncBloom.lnk"))
ok("both kinds of links open SyncBloom", all("SyncBloom.exe" in opens(word) for word in ("syncbloom", "kinomate")))
ok("the settings came along", until(lambda: os.path.exists(settings[1]), 30) and "Old friend" in open(settings[1], encoding="utf-8").read())
subprocess.run(["taskkill", "/F", "/IM", "SyncBloom.exe"], capture_output=True, timeout=30)
time.sleep(2)
subprocess.run([folder + "\\unins000.exe", "/VERYSILENT", "/SUPPRESSMSGBOXES"], timeout=120, check=True)
ok("and it can be removed", until(lambda: not os.path.exists(folder + "\\SyncBloom.exe"), 30))
sys.exit(bool(bad))
