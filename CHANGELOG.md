# What is new

Every version has its part here, and that becomes the text of its release. Until 0.7 SyncBloom was called Kinomate.

## 0.9.4
**An episode counts as soon as it starts.** You need [StremBloom](https://github.com/RobinMiljoen/StremBloom-Stremio) 0.7.2 or newer for AniList.
- After 5 seconds of playing it is in Stremio's Continue Watching, and add-ons such as animeo hear it, just as if you played it in Stremio. Before, that took a minute, and AniList only heard it at the end.
- Did Stremio not hear it, because StremBloom was closed or busy? SyncBloom tries again every minute while you watch.
- A quick look now also changes your place in Stremio, like in Stremio itself.
- **Linux: a video you open from StremBloom plays without a question.** SyncBloom asks StremBloom if you clicked it there. Links from websites still ask first, and on Windows the question stays for now.

## 0.9.3
**One command installs SyncBloom on every Linux now,** with the video player mpv inside.
- It is a Flatpak. It is in your app menu, and the Update button works there too.
- The AppImage is still there, for who wants to use their own mpv or VLC.
- Did you install the Flatpak file of 0.9.1? That one can't update itself. Remove it once with `flatpak uninstall --user io.github.robinmiljoen.SyncBloom` and install this one. Your settings stay.
- Nothing new on Windows or in the AppImage.

There is no 0.9.2: our tests stopped it before it was released.

## 0.9.1
**What you watch in SyncBloom counts in Stremio now.** You need [StremBloom](https://github.com/RobinMiljoen/StremBloom-Stremio) 0.7 or newer.
- **How far you were, watched, and the next episode:** just as if you played it in Stremio. Use **Open in SyncBloom** in StremBloom, a copied link does not say which episode it is.
- **AniList and other lists:** add-ons such as animeo hear it when the episode is finished.
- Switch it off in the menu: **Keep track in Stremio**.
- **Safer:** a Stremio link that another app or a website opens asks you first.

There is no 0.9: our tests stopped it before it was released.

## 0.8
**Kinomate is called SyncBloom now.** It is the same app, with a new name and logo.
- Your settings come along. On Windows, SyncBloom takes the place of Kinomate.
- The Update button of Kinomate 0.5 to 0.7 finds this version by itself.
- Links that start with `kinomate://` keep working.

## 0.7
**Other apps can open a video in Kinomate.**
- The first one is StremGlow (now called StremBloom): right-click a source in Stremio and choose Open in Kinomate. No more copying and pasting links.
- For makers of other apps: `kinomate://play?link=...`.

## 0.6.1
**The Linux download plays the video inside the window too.** In 0.5 to 0.6 mpv always opened in its own window there. Nothing new on Windows.

## 0.6
**YouTube videos with one click.**
- A YouTube link needs the small program yt-dlp. If you don't have it, a bar offers to get it from its own makers. It is checked first, and then the video opens by itself.
- Kinomate keeps it up to date. Nothing is downloaded without your click, and your own yt-dlp goes first.

## 0.5.2
**Small things that were in the way while watching.**
- Enter in the video goes to the message field next to it, Escape goes back. In full screen you still write in the video.
- **Loading...** shows while a new link opens. Before, the old video just stayed there.
- A YouTube link without yt-dlp says what is missing, instead of an unclear error.

## 0.5.1
**Keys, mouse and full screen work in the video.**
- Space, F and F11 did nothing until you clicked the video, and after a while the video did not listen at all any more. Both fixed.
- After full screen the window goes back to how it was, and it opens that way next time.
- A small sideways move on a touchpad no longer makes the whole room jump, again and again.
- On a busy computer the video no longer opens in a window of its own.

## 0.5
**The video plays inside Kinomate's window,** with the people and the chat next to it.
- **Full screen:** double click, F or F11. Would you rather have mpv in its own window? Switch off **Video in this window** in the menu.
- **Update button:** a bar tells you when there is a new version, and one click installs it. From 0.4 you still download this one yourself.
- **Glow** for HDR screens, in the menu: the bright parts of normal video really light up.
- After a lost connection the room no longer goes back to 0:00.
- VLC no longer pulls everyone back after a jump.
- Long Stremio links are recognised as the same video.

## 0.4
**The first release, for Windows and Linux.** Kinomate is built on Syncplay 1.7.6, with a calmer window and easier links.
- **Paste a link and it opens for everyone.** A new video starts at 0:00.
- **It uses the player you already have,** if it can control it. On Windows mpv comes along.
- **Joining late works:** the video your friend has open opens at their place. Links from unknown sites ask first.
- **Stremio closed?** Kinomate says so, waits, and starts the video when Stremio opens.
- Friends can keep using the normal Syncplay.
