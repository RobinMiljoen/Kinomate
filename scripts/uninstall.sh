#!/bin/bash
# Takes Kinomate out of the app menu. This folder and your settings (~/.config/kinomate.ini, ~/.config/Kinomate) stay.
set -euo pipefail
data=${XDG_DATA_HOME:-$HOME/.local/share}
rm -rfv "$data/kinomate/programs"  # yt-dlp, if someone let Kinomate get it
rm -fv "$data/applications/kinomate.desktop" "$data/applications/kinomate-link.desktop" "$data"/icons/hicolor/*/apps/kinomate.png
update-desktop-database "$data/applications" || echo "Could not update the list of apps, that needs update-desktop-database."
