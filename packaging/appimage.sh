#!/bin/bash
# Makes dist/Kinomate-Linux.AppImage from dist/Kinomate. The tools have fixed versions, and are only used when they are exactly these files.
set -euo pipefail
cd "$(dirname "$0")/.."
get() { curl -sSfL -o "$2" "$1"; echo "$3  $2" | sha256sum -c --quiet; }
mkdir -p build; D=build/Kinomate.AppDir; rm -rf "$D"
get https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-x86_64.AppImage build/appimagetool ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0
get https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64 build/runtime 2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d
cp -a dist/Kinomate "$D"
ln -s Kinomate "$D/AppRun"
cp syncplay/resources/hicolor/256x256/apps/syncplay.png "$D/kinomate.png"
cat > "$D/kinomate.desktop" <<X
[Desktop Entry]
Type=Application
Name=Kinomate
Comment=Watch videos together
Exec=Kinomate %u
Icon=kinomate
Categories=AudioVideo;Video;
X
chmod +x build/appimagetool
ARCH=x86_64 build/appimagetool --appimage-extract-and-run --no-appstream --runtime-file build/runtime "$D" dist/Kinomate-Linux.AppImage
ls -la dist/Kinomate-Linux.AppImage
