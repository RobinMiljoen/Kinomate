#!/bin/bash
# Takes SyncBloom out of the app menu. This folder and your settings (~/.config/syncbloom.ini, ~/.config/SyncBloom) stay.
set -euo pipefail
data=${XDG_DATA_HOME:-$HOME/.local/share}
rm -rfv "$data/syncbloom/programs"  # yt-dlp, if someone let SyncBloom get it
rm -fv "$data/applications/syncbloom.desktop" "$data/applications/syncbloom-link.desktop" "$data"/icons/hicolor/*/apps/syncbloom.png
update-desktop-database "$data/applications" || echo "Could not update the list of apps, that needs update-desktop-database."
