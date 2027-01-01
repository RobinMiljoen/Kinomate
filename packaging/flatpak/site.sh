#!/usr/bin/env bash
# Signs a build. Makes build/site, the page that the Flatpak updates from, with the newest version only,
# and build/signed/SyncBloom.flatpak, the file people can download. Who installs that gets updates from our page too.
# Use: GNUPGHOME=folder packaging/flatpak/site.sh SyncBloom.flatpak     The folder has our private key. With PUBLIC_KEY_FILE= and ADDRESS= for a test.
set -euo pipefail
file=$(realpath "$1"); cd "$(dirname "$0")/../.."
address=${ADDRESS:-https://robinmiljoen.github.io/SyncBloom-Syncplay}
[ -f "$file" ]
public=${PUBLIC_KEY_FILE:-packaging/flatpak/syncbloom.gpg}
[ -f "$public" ]
id=io.github.robinmiljoen.SyncBloom; flathub=https://dl.flathub.org/repo/flathub.flatpakrepo
key=$(gpg --show-keys --with-colons "$public" | awk -F: '/^fpr/{print $10; exit}')
sign=(--gpg-sign="$key" --gpg-homedir="${GNUPGHOME:?}")
site=${OUT:-build}/site signed=${OUT:-build}/signed
rm -rf "$site" "$signed"
mkdir -p "$site" "$signed"
ostree --repo="$site/repo" init --mode=archive
flatpak build-import-bundle --no-update-summary "${sign[@]}" "$site/repo" "$file"
flatpak build-update-repo --title=SyncBloom --generate-static-deltas "${sign[@]}" "$site/repo"
flatpak build-bundle --runtime-repo="$flathub" --repo-url="$address/repo" --gpg-keys="$public" "$site/repo" "$signed/SyncBloom.flatpak" "$id"
cat > "$site/SyncBloom.flatpakref" <<R
[Flatpak Ref]
Title=SyncBloom
Name=$id
Branch=master
Url=$address/repo
SuggestRemoteName=syncbloom
Homepage=https://github.com/RobinMiljoen/SyncBloom-Syncplay
IsRuntime=false
GPGKey=$(base64 --wrap=0 "$public")
RuntimeRepo=$flathub
R
cp "$site/SyncBloom.flatpakref" "$signed/"  # Also in the release: GitHub counts downloads there, not on our page
sed -n "s/^syncbloom_version = '\(.*\)'.*/\1/p" syncplay/__init__.py > "$site/version.txt"  # The app reads this when it starts
[ -s "$site/version.txt" ]
cat > "$site/index.html" <<H
<!doctype html><meta charset="utf-8"><title>SyncBloom</title>
<p>SyncBloom's updates for Linux come from here. <a href="https://github.com/RobinMiljoen/SyncBloom-Syncplay">About SyncBloom</a></p>
H
