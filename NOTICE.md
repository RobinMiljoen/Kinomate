# Whose work this builds on

## In this repository
| Project | Licence | What for |
|---|---|---|
| [Syncplay](https://github.com/Syncplay/syncplay) 1.7.6, copyright 2012-2026 Syncplay | [Apache-2.0](LICENSES/Apache-2.0.txt) | The app we change, with its full history |
| python_mpv_jsonipc, by Ian Walton (in `syncplay/vendor`) | Apache-2.0 | Talks to mpv. Changed: it no longer hangs when mpv stops |
| Code from repl.lua, by James Ross-Gowan (in `syncplay/resources/syncplayintf.lua`) | ISC, text in the file | Chat on the video. Not changed |
| Qt.py, by Marcus Ottosson (in `syncplay/vendor`) | MIT | Not changed |
| qt5reactor, by the Twisted contributors (in `syncplay/vendor`) | MIT, text in the file | Not changed |
| darkdetect, by Alberto Sottile (in `syncplay/vendor`) | BSD-3-Clause | Not changed |
| Silk icons, by Mark James | CC BY 2.5 | The small icons. Not changed |
| Silk Companion 1, by Damien Guard | CC BY 3.0 | The small icons. Not changed |
| Padlock icon, by Maxim Basinski | CC BY 3.0 | Not changed |

The full texts and links Syncplay gives for these are in `syncplay/resources/third-party-notices.txt`. All of this keeps its own licence. The people of Syncplay: Uriziel (concept and core), Et0h (window and current lead), Tomasz Kowalczyk / Fluxid (the first SyncPlay), and everyone in the git history.

## What we changed in Syncplay (2026)
Every changed Python file says so at the top. The exact changes: `git diff 993232a`.
- `client.py`, `constants.py`: stay in the room without a player, catch up with the room, calmer messages, safe handling of links, own settings file
- `players/vlc.py`: after a jump, VLC's old place is no longer passed on to the room
- `players/mpv.py`, `players/vlc.py`, `python_mpv_jsonipc.py`: closing the player no longer closes the app, no freeze
- `clientManager.py`: closes the windows in order at the end, no crash
- `ui/gui.py`, `ui/GuiConfiguration.py`, `ui/ConfigurationGetter.py`: the new buttons and the link bar, own name
- `client.py`, `constants.py`, `ui/gui.py`: Syncplay's check for its own updates is gone, `updater.py` looks for a new SyncBloom
- `client.py`: shows and opens a link of a friend that is not in the shared playlist, joins a friend instead of starting again, says when Stremio is closed
- `players/mpv.py`: play or a jump right after opening a link no longer pulls everyone back to 0:00
- `client.py`: after a lost connection nobody goes back to 0:00. The idea for the check in `updateGlobalState` is from [pull request 837](https://github.com/Syncplay/syncplay/pull/837) for Syncplay, by soredake (Apache-2.0)
- `players/mpv.py`: also, a folder called mpv is no longer taken for the player, and finding mpv on Windows
- `players/playerFactory.py`: starts with the player someone already uses
- `players/mpv.py`, `utils.py`, `ui/ConfigurationGetter.py`, `constants.py`, `client.py`: the glow for normal video, and a normal title in mpv (`players/basePlayer.py`, `players/mpvnet.py`, `players/iina.py`, `players/memento.py`: no glow there)
- `players/mplayer.py`: no longer takes Windows Media Player for MPlayer
- `ep_client.py`, `utils.py`: the Linux download starts players with the computer's own libraries
- `utils.py`: finds the mpv from our installer, and writes errors to a file when there is no console
- `messages.py`, `messages_en.py`, `__init__.py`: our name and new texts
- Syncplay's logo has other colours, in every image of the app: `icon.ico`, `icon.icns`, `syncplay.png`, `syncplayAbout*.png`, `iina-bkg.png` and `hicolor/`. The file names stayed. The logo is Syncplay's (`icon/syncplay-logo.png`, unchanged), `scripts/make-icons.sh` only changes the colours
- `README.md` is new, `LICENSE` moved to `LICENSES/Apache-2.0.txt`, `.github/workflows/build.yml` only runs by hand

New and ours, GPL-3.0: `syncplay/ui/look.py` (the look of the windows), `syncplay/ui/video.py` (the video inside the window), `syncplay/updater.py` (new versions), `syncplay/watched.py` (tells Stremio what was watched), `syncplay/oldname.py` (settings from when we were called Kinomate), `syncplay/videoprogram.py` (gets yt-dlp, which is not part of SyncBloom, when someone asks for it), `syncplay/players/defaultPlayer.py`, `packaging/`, `syncplay/resources/look-arrow.png`, `syncplay/players/glow.py`, `syncplay/resources/glow.lua`, `syncplay/resources/anime-glow.glsl` (the glow shader, our own, from [StremBloom](https://github.com/RobinMiljoen/StremBloom-Stremio)), `scripts/`, `tests/`, `mpv/`, `icon/`.

## Used, but not in this repository
| Project | Licence |
|---|---|
| [mpv](https://github.com/mpv-player/mpv), the video player | GPL-2.0-or-later, parts LGPL-2.1-or-later |
| [uosc](https://github.com/tomasklaen/uosc), a skin for mpv | LGPL-2.1 |
| [PySide6 / Qt](https://www.qt.io) | LGPL-3.0 |
| [Twisted](https://github.com/twisted/twisted) | MIT |
| [Python](https://www.python.org) | PSF-2.0 |
| [pywin32](https://github.com/mhammond/pywin32) | PSF-2.0 |
| [certifi](https://github.com/certifi/python-certifi) | MPL-2.0 |
| [PyInstaller](https://github.com/pyinstaller/pyinstaller), makes the Windows app | GPL-2.0-or-later, with an exception for the apps it makes |
| [Inno Setup](https://jrsoftware.org/isinfo.php), makes the Windows installer | Inno Setup License |
| [AppImage](https://github.com/AppImage), makes the one file for Linux | MIT |

The downloads have these with them, with their licences in the folder `licences`. mpv is not in them: on Windows the installer gets it from mpv's own page, on Linux it is your own.

[Stremio](https://www.stremio.com) is a separate app. SyncBloom only opens links that you or a friend copied from it.
