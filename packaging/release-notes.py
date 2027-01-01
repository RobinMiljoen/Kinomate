"""The text of a release: what is new in this version (CHANGELOG.md), then how to install it.
python3 packaging/release-notes.py        prints it for the version in syncplay/__init__.py. Stops if CHANGELOG.md has no part for it"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def news(version):
    parts = re.split(r"^## (.+)\n", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), flags=re.M)
    found = [text.strip() for name, text in zip(parts[1::2], parts[2::2]) if name.strip() == version]
    if len(found) != 1 or not found[0]:
        sys.exit(f"CHANGELOG.md needs one part '## {version}' that says what is new")
    return "## What is new\n" + found[0]


if __name__ == "__main__":
    version = re.search(r"^syncbloom_version = '(.+?)'", (ROOT / "syncplay/__init__.py").read_text(encoding="utf-8"), re.M)[1]
    print(news(version) + "\n\n" + (ROOT / "packaging/release-notes.md").read_text(encoding="utf-8").strip())
