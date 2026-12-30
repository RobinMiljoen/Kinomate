#!/bin/bash
# Takes Kinomate out of the app menu. This folder and your settings (~/.config/kinomate.ini, ~/.config/Kinomate) stay.
set -euo pipefail
data=${XDG_DATA_HOME:-$HOME/.local/share}
rm -fv "$data/applications/kinomate.desktop" "$data"/icons/hicolor/*/apps/kinomate.png
