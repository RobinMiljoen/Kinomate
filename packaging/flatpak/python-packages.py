"""Writes python-packages.json: the packages of packaging/requirements.txt with their addresses and checksums, for the Flatpak.
Run it after changing requirements.txt, in the Python of the Flatpak's base, because that decides which files fit:
flatpak run --share=network --filesystem="$PWD" --command=python3 org.freedesktop.Sdk//26.08 packaging/flatpak/python-packages.py"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "..", "requirements.txt"), encoding="utf-8") as file:
    wanted = [line.split("#")[0].strip() for line in file]
wanted = [line for line in wanted if line and not line.startswith(("pyinstaller", "pywin32"))]
report = subprocess.run([sys.executable, "-m", "pip", "install", "--dry-run", "--ignore-installed", "--quiet", "--only-binary=:all:", "--report=-"] + wanted,
                        check=True, stdout=subprocess.PIPE).stdout
sources = []
for package in json.loads(report)["install"]:
    place = package["download_info"]
    sources.append({"type": "file", "url": place["url"], "sha256": place["archive_info"]["hashes"]["sha256"]})
    print(package["metadata"]["name"], package["metadata"]["version"])
module = {"name": "python-packages", "buildsystem": "simple", "sources": sorted(sources, key=lambda source: source["url"].rsplit("/", 1)[1].lower()),
          "build-commands": ["pip3 install --no-index --no-deps --ignore-installed --no-warn-script-location --prefix=/app *.whl"]}
with open(os.path.join(HERE, "python-packages.json"), "w", encoding="utf-8") as file:
    json.dump(module, file, indent=4)
    file.write("\n")
