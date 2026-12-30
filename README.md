# MiruTomo

Watch films, series and anime together with friends, each on your own PC, in sync. Miru (見る) is Japanese for "watch", tomo (友) for "friend".

MiruTomo is [Syncplay](https://syncplay.pl) with changes that make it calmer and easier to use. Everything Syncplay can do is still in it, and it uses the same servers and rooms: friends can keep using the normal Syncplay.

**Status: early test version.** Tested on Linux with mpv, not on Windows yet. There is no ready app to download, you run it from this folder.

**Not made by the people of Syncplay, and not connected to them.** The name and logo of Syncplay are theirs. Problems with MiruTomo belong here, not with them.

## What is different
- **Closing the player keeps you in the room.** The Open player button brings the video back at the place where your friends are.
- **Paste link button.** In Stremio: right-click a source, copy the stream link, paste it here. It opens for everyone, paused at the start. A Stremio link needs Stremio open on every PC.
- **A link from an unknown site asks first,** in one bar with the name of the site: Open, Always open links from this site, or Not now. Links from sites you trust, and from Stremio itself, open right away.
- **Calmer messages on the video.** "X paused" only when someone really paused, warnings once instead of several times a second, and "Sam opened a Stremio video" instead of a long link.
- **Fixed:** a freeze of up to two minutes when mpv stops, and a badly written link that made everyone in the room lose the connection again and again.

## Ideas for later
- A new look for the window
- A Start a party button, where one person chooses what everyone watches (Syncplay's managed rooms can already do this)
- The video inside the MiruTomo window
- A ready app for Windows and Linux

## Install it (Linux)
It needs Python, PySide6, Twisted and mpv. The three packages with "pem", "openssl" and "service-identity" make the connection encrypted. On CachyOS or Arch:
```bash
sudo pacman -S --needed mpv pyside6 python-twisted python-pem python-pyopenssl python-service-identity
```
```bash
scripts/install.sh
```
This puts MiruTomo in the app menu, next to a normal Syncplay if you have one, and copies your Syncplay settings once. After that it has its own: `~/.config/mirutomo.ini`. It runs from this folder, so don't move the folder. Remove it with `scripts/uninstall.sh`.

**Nicer buttons in mpv (advice):** install [uosc](https://github.com/tomasklaen/uosc) and put `mpv/uosc.conf` in `~/.config/mpv/script-opts/`. Then set `chatmoveosd = False` in `~/.config/mirutomo.ini`, or the two get in each other's way.

## What is here
| Path | What it is |
|---|---|
| `syncplay/` | The app. It keeps Syncplay's file names, so fixes from Syncplay are easy to take over |
| `scripts/` | Install, uninstall, and making the icons |
| `mpv/uosc.conf` | Our settings for the uosc skin |
| `icon/mirutomo.svg` | The icon |
| `tests/test.sh` | Tests the app next to the original Syncplay, about a minute |

`ci/`, `docs/`, `GNUmakefile`, `setup.py` and the `build` files are Syncplay's own and still use its name. They are not adapted yet: don't share packages made with them.

## When Syncplay gets an update
MiruTomo is a full copy, built on Syncplay 1.7.6, so nothing has to be updated. To take over a new version anyway:
```bash
git remote add syncplay https://github.com/Syncplay/syncplay
```
```bash
git fetch syncplay --tags
```
Then `git merge` the new version's tag, and run `bash tests/test.sh`.

## Made with AI
The changes in this project were written with AI (Claude). They build on the work of the people of Syncplay. Everyone whose work is in here is in [NOTICE.md](NOTICE.md).

## Licence
MiruTomo is free. Use it, copy it and change it as you like. Please don't sell it. (That is a request, not an extra rule: the licence below is what counts.)

[GPL-3.0](LICENSE) for MiruTomo as a whole and for our changes. Syncplay's own code stays under the [Apache License 2.0](LICENSES/Apache-2.0.txt), which allows this.
