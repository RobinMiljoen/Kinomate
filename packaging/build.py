"""Makes the folder dist/SyncBloom with the whole app in it, on Windows or Linux: python packaging/build.py
After that, packaging/installer.iss (Inno Setup 6.5 or newer) or packaging/appimage.sh makes one file of it."""
import importlib.metadata
import os
import re
import shutil
import sys

import PyInstaller.__main__

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, ROOT)
from syncplay import syncbloom_version

WINDOWS = sys.platform == "win32"
numbers = tuple(int(number) for number in (syncbloom_version + ".0.0.0").split(".")[:4])
os.makedirs("build", exist_ok=True)
with open("build/version.txt", "w", encoding="utf-8") as file:
    file.write("""VSVersionInfo(ffi=FixedFileInfo(filevers={0}, prodvers={0}), kids=[
StringFileInfo([StringTable('040904B0', [StringStruct('ProductName', 'SyncBloom'), StringStruct('FileDescription', 'SyncBloom'),
StringStruct('ProductVersion', '{1}'), StringStruct('FileVersion', '{1}'), StringStruct('LegalCopyright', 'GPL-3.0, built on Syncplay')])]),
VarFileInfo([VarStruct('Translation', [1033, 1200])])])""".format(numbers, syncbloom_version))

arguments = ["syncplayClient.py", "--name", "SyncBloom", "--windowed", "--noconfirm", "--clean",
             "--add-data", "syncplay/resources{}resources".format(os.pathsep), "--exclude-module", "tkinter"]
# Syncplay finds these while running, so PyInstaller can't see that they are needed
modules = ["PySide6.QtCore", "PySide6.QtGui", "PySide6.QtWidgets", "PySide6.QtNetwork", "service_identity"]
if WINDOWS:
    arguments += ["--icon", "syncplay/resources/icon.ico", "--version-file", "build/version.txt"]
    modules += ["win32event", "win32api", "win32con", "win32gui"]
for module in modules:
    arguments += ["--hidden-import", module]
arguments += ["--collect-submodules", "attr"]  # Twisted uses it. Newer versions load their parts only when needed, so PyInstaller misses them
PyInstaller.__main__.run(arguments)

# Everyone's licence goes along with their work
target = os.path.join("dist", "SyncBloom", "licences")
os.makedirs(target)
for name in ("LICENSE", "NOTICE.md", "LICENSES/Apache-2.0.txt"):
    shutil.copy(name, target)
python = [os.path.join(sys.base_prefix, "LICENSE.txt"), os.path.join(os.path.dirname(os.__file__), "LICENSE.txt")]
shutil.copy(next(path for path in python if os.path.isfile(path)), os.path.join(target, "Python.txt"))
count = 0
for package in importlib.metadata.distributions():
    for path in package.files or []:
        if re.search(r"(licen[cs]e|copying|notice)", path.name, re.I) and path.suffix.lower() in ("", ".txt", ".md", ".rst", ".apache", ".bsd"):
            source = str(path.locate())
            if os.path.isfile(source):
                shutil.copy(source, os.path.join(target, "{}-{}".format(package.metadata["Name"], path.name)))
                count += 1
assert count > 5, "The licences of the packages were not found"
print("SyncBloom {} is in dist/SyncBloom, with {} licence files".format(syncbloom_version, count))
