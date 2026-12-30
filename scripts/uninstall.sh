#!/bin/bash
# Takes MiruTomo out of the app menu. This folder and your settings (~/.config/mirutomo.ini, ~/.config/MiruTomo) stay.
set -euo pipefail
data=${XDG_DATA_HOME:-$HOME/.local/share}
rm -fv "$data/applications/mirutomo.desktop" "$data"/icons/hicolor/*/apps/mirutomo.png
