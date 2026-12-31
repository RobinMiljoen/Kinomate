#!/bin/bash
# Puts SyncBloom in the app menu, for this user only. It runs from this folder, so do not move the folder afterwards.
# Undo: scripts/uninstall.sh
set -euo pipefail
cd "$(dirname "$0")/.."
data=${XDG_DATA_HOME:-$HOME/.local/share}; config=${XDG_CONFIG_HOME:-$HOME/.config}
python3 -c 'import PySide6, twisted' || { echo "Missing: PySide6 and Twisted. On Arch or CachyOS: sudo pacman -S pyside6 python-twisted python-pem python-pyopenssl python-service-identity mpv"; exit 1; }
python3 -c 'import pem, OpenSSL, service_identity' || echo "Warning: without pem, pyOpenSSL and service-identity the connection is NOT encrypted."
mkdir -p "$data/applications" "$config"
for d in syncplay/resources/hicolor/*/; do install -Dm644 "$d/apps/syncplay.png" "$data/icons/hicolor/$(basename "$d")/apps/syncbloom.png"; done
cat > "$data/applications/syncbloom.desktop" <<D
[Desktop Entry]
Type=Application
Name=SyncBloom
Comment=Watch videos together
Exec=/usr/bin/python3 "$PWD/syncplayClient.py" %u
Icon=syncbloom
Categories=AudioVideo;Video;
Keywords=syncplay;watch;together;video;sync;
MimeType=x-scheme-handler/syncbloom;x-scheme-handler/kinomate;
D
rm -f "$data/applications/syncbloom-link.desktop"  # From the AppImage, or there are two apps for the same links
rm -f "$data/applications/kinomate.desktop" "$data/applications/kinomate-link.desktop" "$data"/icons/hicolor/*/apps/kinomate.png  # Our old name
update-desktop-database "$data/applications" || echo "Warning: 'Open in SyncBloom' in other apps may not work. It needs update-desktop-database, from the package desktop-file-utils."
if [ ! -e "$config/syncbloom.ini" ] && [ ! -e "$config/kinomate.ini" ] && [ -e "$config/syncplay.ini" ]; then
    cp -p "$config/syncplay.ini" "$config/syncbloom.ini"
    sed -i 's/^checkforupdatesautomatically *=.*/checkforupdatesautomatically = False/' "$config/syncbloom.ini"
    echo "Your Syncplay settings were copied to $config/syncbloom.ini"
fi
echo "SyncBloom is in the app menu now."
