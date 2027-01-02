<h1><picture><source media="(prefers-color-scheme: dark)" srcset="icon/title-dark.png"><img src="icon/title-light.png" width="410" alt="SyncBloom"></picture></h1>

Watch films, series and anime together with friends, each on your own PC, in sync. **An unofficial version of Syncplay.** Until version 0.7 it was called Kinomate.

SyncBloom is [Syncplay](https://syncplay.pl) with changes that make it calmer and easier to use. Everything Syncplay can do is still in it, and it uses the same servers and rooms: friends can keep using the normal Syncplay.

**Status: early test version,** for Windows and Linux. Every release is tested on both by GitHub first.

## Get it on Windows
For Windows 10 or 11 (64-bit). Everything you need comes along.
1. **Download** [SyncBloom-Setup.exe](https://github.com/RobinMiljoen/SyncBloom-Syncplay/releases/latest/download/SyncBloom-Setup.exe) and open it.
2. **Does Windows say "Windows protected your PC"?** Click **More info**, then **Run anyway**. It says that because the app is new and not signed, which costs money every year.
3. **Type your name and a room,** and click **Join**. Friends who type the same room watch along.

To remove it: Windows' Settings, Apps.

## Get it on Linux
**The same for every Linux.** Everything you need comes along, also the video player. For a 64-bit PC.

**1. Install it.** Copy this into a terminal, and answer every question with `y`. The first time it also downloads a base, up to about 1 GB.
```bash
flatpak install --user https://github.com/RobinMiljoen/SyncBloom-Syncplay/releases/latest/download/SyncBloom.flatpakref
```
**2. Open SyncBloom** from your app menu, type your name and a room, and click **Join**. Friends who type the same room watch along.

| Question | Answer |
|---|---|
| `flatpak: command not found`? | Install Flatpak first. CachyOS and Arch: `sudo pacman -S flatpak`. Ubuntu, Mint and Debian: `sudo apt install flatpak` |
| Not in the app menu? | Log out and in once, or type `flatpak run io.github.robinmiljoen.SyncBloom` |
| How do I update? | Click **Update** when SyncBloom says there is a new version |
| How do I remove it? | `flatpak uninstall --user io.github.robinmiljoen.SyncBloom` |
| Installed on 1 January 2027, from the file `SyncBloom.flatpak` (0.9.1)? | That one can't update. Remove it with the line above, and do step 1 again. Your settings stay |
| Something does not work? | See [other ways to install](#other-ways-to-install), at the bottom |

**Not made by the people of Syncplay, and not connected to them.** The name and logo of Syncplay are theirs. Our icon is their logo in other colours, to show what SyncBloom is built on. Problems with SyncBloom belong here, not with them.

## What is different
- **The video plays inside SyncBloom,** with the people and the chat next to it. Double-click or press F or F11 for full screen, with only the video. This works with mpv, on Windows and Linux. You rather have it in its own window, as in Syncplay? Switch off **Video in this window** in the menu. If it can't be shown inside, that happens by itself.
- **It starts with the video player you already use,** if it is one it can control: mpv, VLC, MPC-HC, MPC-BE or mpv.net. Otherwise it uses mpv. Choose another one in Settings.
- **Glow for normal video** (mpv, in the menu): the bright parts really light up on an HDR screen with HDR switched on. Off at first, Ctrl+G in the player switches it too. Real HDR video is left alone.
- **A normal title in mpv** instead of a piece of a long link.
- **A calmer window.** At the start you only type a name and a room, the server is filled in (`syncplay.pl:8997`). Friends on the normal Syncplay need that same address, also the number. After that: a field for a link, the chat, and who is ready. Everything else from Syncplay is in the menu, and technical messages are in a separate log.
- **A new video starts at 0:00,** paused, for everyone. If a friend already has it open, you join at their place.
- **Closing the player keeps you in the room.** The Open the video again button brings it back at the place where your friends are.
- **Joining late works.** The link a friend is watching opens at their place, also when they use the normal Syncplay and opened it without the shared playlist. If Stremio is closed on your PC, SyncBloom says so and starts the video when you open it.
- **Links are easy.** In Stremio: right-click a source, copy the stream link, click Paste. Or type a link. It opens for everyone, paused at the start. A Stremio link needs Stremio open on every PC.
- **Straight from Stremio** with [StremBloom](https://github.com/RobinMiljoen/StremBloom-Stremio): right-click a source, **Open in SyncBloom**. If SyncBloom is open, the video starts there. With StremBloom 0.7.2 on Linux it plays right away, because SyncBloom asks StremBloom if you clicked it. Otherwise it asks first, because any website can send a link this way. Click Play and it starts for everyone in the room. Other apps can use it too: `syncbloom://play?link=` and then the encoded link. The AppImage tells your computer about it at every start, in `~/.local/share/applications/syncbloom-link.desktop`. Do you stop using SyncBloom? Delete that file.
- **Stremio knows what you watched here.** Open a video with **Open in SyncBloom** in StremBloom 0.7 or newer, and a few seconds after it starts it is in Continue Watching, and Stremio remembers how far you were. At 90% it counts as watched and the next episode comes up in Continue Watching, also on your other devices. Trackers in your Stremio, such as animeo for AniList, hear it as soon as the episode starts (with StremBloom 0.7.2; with an older one when it is finished). It also works for friends in the room who have StremBloom: each in their own account. Skipping to the end does not count. If StremBloom is closed when the video ends, it hears it later, up to a week. Switch it off with **Keep track in Stremio** in the menu.
- **YouTube works too.** The first time, one click gets [yt-dlp](https://github.com/yt-dlp/yt-dlp), the free program that is needed for it. It is only for SyncBloom, in its own folder, and it is kept up to date. Everyone who watches along needs it.
- **A link from an unknown site asks first,** in one bar with the name of the site: Play, Always allow this site, or No. Links that friends share from sites you trust, and from Stremio, open right away.
- **Calmer messages on the video.** "X paused" only when someone really paused, warnings once instead of several times a second, and "Sam opened a Stremio video" instead of a long link.
- **Updates with one click.** When there is a new version, a bar in the window says so. Click Update: SyncBloom downloads it from this page, checks that it is the right file, and opens again. Nothing happens before that click.
- **Fixed:** the video jumping to 0:00 after the connection was gone for a moment, a freeze of up to two minutes when mpv stops, and a badly written link that made everyone in the room lose the connection again and again.

## Found a bug, or have an idea?
Please tell us! [Open an issue](https://github.com/RobinMiljoen/SyncBloom-Syncplay/issues/new/choose) for anything: a bug, a feature you miss, or something that could be easier or clearer. Small things are welcome too. You only need a free GitHub account.

For a bug, please write what you did, what happened, your version of SyncBloom, and if you use Windows or Linux, and which video player. Issues are public, so leave out personal things, such as room names, passwords and private links.

## Ideas for later
- A Start a party button, where one person chooses what everyone watches (Syncplay's managed rooms can already do this)

## Run it from this folder (Linux)
To change the code, or to have it in the app menu. It needs Python, PySide6, Twisted and mpv. The three packages with "pem", "openssl" and "service-identity" make the connection encrypted. On CachyOS or Arch:
```bash
sudo pacman -S --needed mpv pyside6 python-twisted python-pem python-pyopenssl python-service-identity
```
```bash
scripts/install.sh
```
This puts SyncBloom in the app menu, next to a normal Syncplay if you have one, and copies your Syncplay settings once. After that it has its own: `~/.config/syncbloom.ini`. It runs from this folder, so don't move the folder. Remove it with `scripts/uninstall.sh`.

**Nicer buttons in mpv (advice):** install [uosc](https://github.com/tomasklaen/uosc) and put `mpv/uosc.conf` in `~/.config/mpv/script-opts/`. Then set `chatmoveosd = False` in `~/.config/syncbloom.ini`, or the two get in each other's way.

## What is here
| Path | What it is |
|---|---|
| `syncplay/` | The app. It keeps Syncplay's file names, so fixes from Syncplay are easy to take over |
| `syncplay/ui/look.py` | The look of the windows |
| `syncplay/ui/video.py` | The video inside the window |
| `syncplay/openlink.py` | Takes links from other apps, and passes them to the SyncBloom that is already open |
| `syncplay/watched.py` | Tells StremBloom what was watched, over a local socket or pipe that websites can't reach. What is still waiting is in `watched.json` in SyncBloom's data folder (`~/.local/share/syncbloom`, on Windows `%LOCALAPPDATA%\SyncBloom`) |
| `syncplay/updater.py` | Finds, downloads and installs a new version. It looks for the names `SyncBloom-Setup.exe` and `SyncBloom-Linux.AppImage` in the newest release, so keep those. Kinomate 0.5 to 0.7, our old name, looks for `Kinomate-Setup.exe` and `Kinomate-Linux.AppImage` |
| `syncplay/flatpakupdate.py` | The same for the Flatpak: it asks Flatpak to do it. The new version comes from [our own page](https://robinmiljoen.github.io/SyncBloom-Syncplay) and must have our signature (`packaging/flatpak/syncbloom.gpg`) |
| `syncplay/oldname.py` | Copies the settings of Kinomate, once |
| `scripts/` | Install and uninstall on Linux, and making the icons |
| `packaging/` | Makes the downloads for Windows and Linux. GitHub does it after every change and tries them (`tests/windows.py`, `tests/appimage.py`). The Flatpak is in `packaging/flatpak/`, `build.sh` there makes it on your own PC. For a release: change `syncbloom_version` in `syncplay/__init__.py`, then push a tag with the same number, like `v0.4` |
| `mpv/uosc.conf` | Our settings for the uosc skin |
| `icon/` | Syncplay's logo, and the title above. `scripts/make-icons.sh` changes the colours and makes every icon |
| `tests/test.sh` | Tests the app next to the original Syncplay, a few minutes. The parts with a picture run on an invisible screen and need KDE |
| `tests/flatpak.sh`, `tests/flatpak-update.sh` | The Flatpak on an invisible screen, and a real update of it. Run `packaging/flatpak/build.sh` first |
| `tests/real-syncplay.sh` | The original Syncplay and SyncBloom together in one room, about a minute |

`ci/`, `docs/`, `GNUmakefile`, `setup.py` and the `build` files in the main folder are Syncplay's own and still use its name. They are not adapted yet: don't share packages made with them.

## When Syncplay gets an update
SyncBloom is a full copy, built on Syncplay 1.7.6, so nothing has to be updated. To take over a new version anyway:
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
SyncBloom is free. Use it, copy it and change it as you like. Please don't sell it. (That is a request, not an extra rule: the licence below is what counts.)

[GPL-3.0](LICENSE) for SyncBloom as a whole and for our changes. Syncplay's own code stays under the [Apache License 2.0](LICENSES/Apache-2.0.txt), which allows this.

## Other ways to install
<details>
<summary>Linux without Flatpak: the AppImage</summary>

This one uses the mpv or VLC of your own computer.

For a 64-bit PC. Open a terminal and do these three steps.

**1. Install mpv,** the video player that SyncBloom uses. **Copy only the line for your Linux:**

**Arch, CachyOS, EndeavourOS or Manjaro:**
```bash
sudo pacman -S --needed mpv
```
**Ubuntu, Mint, Debian or Pop!_OS:**
```bash
sudo apt install mpv libmpv2
```
**Fedora:**
```bash
sudo dnf install mpv mpv-libs
```
Does it say `apt: command not found`, or the same about `pacman` or `dnf`? Then that line is for another Linux. Take one of the others, nothing is broken.

**2. Download SyncBloom** to your home folder:
```bash
curl -fL -o ~/SyncBloom.AppImage https://github.com/RobinMiljoen/SyncBloom-Syncplay/releases/latest/download/SyncBloom-Linux.AppImage
```

**3. Open it:**
```bash
chmod +x ~/SyncBloom.AppImage && ~/SyncBloom.AppImage
```
Type your name and a room, and click **Join**. Friends who type the same room watch along.

| Question | Answer |
|---|---|
| How do I open it next time? | Open `SyncBloom.AppImage` in your home folder. It is not in your app menu, because nothing gets installed |
| How do I update? | Click **Update** when SyncBloom says there is a new version |
| How do I remove it? | Delete `SyncBloom.AppImage`. To remove everything, also delete `~/.config/syncbloom.ini`, `~/.config/SyncBloom` and `~/.local/share/applications/syncbloom-link.desktop` |
| I have another Linux | Install mpv from its own software store, then do steps 2 and 3 |
| It can't find my player | SyncBloom can't use the Flatpak version of mpv or VLC. Install the normal one |

</details>

<details>
<summary>Older versions, for Windows and Linux</summary>

They are all still under [Releases](https://github.com/RobinMiljoen/SyncBloom-Syncplay/releases). Open a version and download the file for your computer.

</details>
