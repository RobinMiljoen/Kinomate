#!/bin/bash
# Puts Kinomate in the app menu, for this user only. It runs from this folder, so do not move the folder afterwards.
# Undo: scripts/uninstall.sh
set -euo pipefail
cd "$(dirname "$0")/.."
data=${XDG_DATA_HOME:-$HOME/.local/share}; config=${XDG_CONFIG_HOME:-$HOME/.config}
python3 -c 'import PySide6, twisted' || { echo "Missing: PySide6 and Twisted. On Arch or CachyOS: sudo pacman -S pyside6 python-twisted python-pem python-pyopenssl python-service-identity mpv"; exit 1; }
python3 -c 'import pem, OpenSSL, service_identity' || echo "Warning: without pem, pyOpenSSL and service-identity the connection is NOT encrypted."
mkdir -p "$data/applications" "$config"
for d in syncplay/resources/hicolor/*/; do install -Dm644 "$d/apps/syncplay.png" "$data/icons/hicolor/$(basename "$d")/apps/kinomate.png"; done
cat > "$data/applications/kinomate.desktop" <<D
[Desktop Entry]
Type=Application
Name=Kinomate
Comment=Watch videos together
Exec=/usr/bin/python3 "$PWD/syncplayClient.py" %u
Icon=kinomate
Categories=AudioVideo;Video;
Keywords=syncplay;watch;together;video;sync;
MimeType=x-scheme-handler/kinomate;
D
rm -f "$data/applications/kinomate-link.desktop"  # From the AppImage, or there are two apps for the same links
update-desktop-database "$data/applications" || echo "Warning: 'Open in Kinomate' in other apps may not work. It needs update-desktop-database, from the package desktop-file-utils."
if [ ! -e "$config/kinomate.ini" ] && [ -e "$config/syncplay.ini" ]; then
    cp -p "$config/syncplay.ini" "$config/kinomate.ini"
    sed -i 's/^checkforupdatesautomatically *=.*/checkforupdatesautomatically = False/' "$config/kinomate.ini"
    echo "Your Syncplay settings were copied to $config/kinomate.ini"
fi
echo "Kinomate is in the app menu now."
