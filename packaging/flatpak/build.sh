#!/usr/bin/env bash
# Builds the Flatpak in build/flatpak, its own Flatpak folder: nothing is installed on your computer.
# Try it:    FLATPAK_USER_DIR=$PWD/build/flatpak/installed flatpak run --user io.github.robinmiljoen.SyncBloom
# One file:  build/flatpak/SyncBloom.flatpak
# Undo:      remove build/flatpak
set -euo pipefail
cd "$(dirname "$0")/../.."
id=io.github.robinmiljoen.SyncBloom; out=$PWD/build/flatpak
mkdir -p "$out"
export FLATPAK_USER_DIR=$out/installed
flathub=https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak remote-add --user --if-not-exists flathub "$flathub"
flatpak install --user --noninteractive --or-update flathub org.freedesktop.Sdk//26.08 org.freedesktop.Platform//26.08
if command -v flatpak-builder > /dev/null; then
    builder=(flatpak-builder)  # GitHub's Ubuntu. The Flatpak of the builder can't check our icons there
else
    flatpak install --user --noninteractive --or-update flathub org.flatpak.Builder
    # Not through the builder's own start script: that always takes the normal Flatpak folder
    builder=(flatpak run --user --env=FLATPAK_USER_DIR="$FLATPAK_USER_DIR" --filesystem="$out" --filesystem="$FLATPAK_USER_DIR" --command=flatpak-builder org.flatpak.Builder)
fi
"${builder[@]}" --user --install --force-clean --ccache --disable-rofiles-fuse --state-dir="$out/state" --repo="$out/repo" "$out/app" "packaging/flatpak/$id.yaml"
flatpak build-bundle --runtime-repo="$flathub" "$out/repo" "$out/SyncBloom.flatpak" "$id"
ls -lh "$out/SyncBloom.flatpak"
