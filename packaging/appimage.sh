#!/bin/bash
# Makes dist/SyncBloom-Linux.AppImage from dist/SyncBloom. The tools have fixed versions, and are only used when they are exactly these files.
set -euo pipefail
cd "$(dirname "$0")/.."
get() { curl -sSfL -o "$2" "$1"; echo "$3  $2" | sha256sum -c --quiet; }
mkdir -p build; D=build/SyncBloom.AppDir; rm -rf "$D"
get https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-x86_64.AppImage build/appimagetool ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0
get https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64 build/runtime 2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d
cp -a dist/SyncBloom "$D"
# These must come from the computer itself, or graphics and fonts can break. The list is AppImage's own:
# https://github.com/AppImageCommunity/pkg2appimage/blob/master/excludelist
for name in libX11-xcb.so.1 libX11.so.6 libcom_err.so.2 libexpat.so.1 libfontconfig.so.1 libfreetype.so.6 libfribidi.so.0 \
            libgbm.so.1 libgcc_s.so.1 libgpg-error.so.0 libharfbuzz.so.0 libstdc++.so.6 libuuid.so.1 libz.so.1; do
  rm -f "$D/_internal/$name"
done
# Old GTK from the computer that builds this, only for the look of file windows on GNOME
rm -f "$D"/_internal/libgtk-3* "$D"/_internal/libgdk* "$D"/_internal/PySide6/Qt/plugins/platformthemes/libqgtk3.so
# The other libraries of the computer that builds this are only for people who miss them, see AppRun. Else the video can't be in the
# window: mpv comes from the person's computer, is newer, and needs newer ones than these.
for file in "$D"/_internal/lib*.so*; do
  name=$(basename "$file")
  case $name in libQt6*|libicu*|libpyside6*|libshiboken6*|libpython*) continue;; esac
  mkdir -p "$D/libraries/$name"; mv "$file" "$D/libraries/$name/"
done
[ -d "$D/libraries/libglib-2.0.so.0" ]  # Else the list above no longer fits
install -m 755 packaging/AppRun "$D/AppRun"
cp syncplay/resources/hicolor/256x256/apps/syncplay.png "$D/syncbloom.png"
cat > "$D/syncbloom.desktop" <<X
[Desktop Entry]
Type=Application
Name=SyncBloom
Comment=Watch videos together
Exec=SyncBloom %u
Icon=syncbloom
Categories=AudioVideo;Video;
X
chmod +x build/appimagetool
ARCH=x86_64 build/appimagetool --appimage-extract-and-run --no-appstream --runtime-file build/runtime "$D" dist/SyncBloom-Linux.AppImage
ls -la dist/SyncBloom-Linux.AppImage
