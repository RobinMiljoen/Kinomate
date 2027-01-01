#!/bin/bash
# A real update of the Flatpak, from a page on this PC with its own test key: installs the last build, offers a newer one,
# clicks Update in the real window, and looks if the newer one opens by itself. Then offers one with a wrong signature.
# It has its own Flatpak folder and home: your own SyncBloom is not touched.  bash tests/flatpak-update.sh
# Needs packaging/flatpak/build.sh first, kwin_wayland, spectacle, ostree and gpg.
T=$(cd "$(dirname "$0")" && pwd); R=$(dirname "$T"); export T R ID=io.github.robinmiljoen.SyncBloom
S=$(mktemp -d "$HOME/.cache/syncbloom-flatpak-update.XXXXXX") || exit 1; export S
run=$(mktemp -d "/run/user/$(id -u)/sbu.XXXX") || exit 1; port=$((22000 + RANDOM % 900)); export ADDRESS=http://127.0.0.1:$port
clean() {
  kill "$web"
  for p in /proc/[0-9]*; do p=${p#/proc/}; [ "$p" = $$ ] && continue
    tr '\0' '\n' < "/proc/$p/environ" 2>/dev/null | grep -qxF "XDG_RUNTIME_DIR=$run" && kill "$p"; done 2>/dev/null
  sleep 1; fusermount3 -uz "$run/doc" 2>/dev/null; rm -rf "${run:?}"
}
trap clean EXIT
F=0; ok() { if [ "$2" = 1 ]; then echo "ok   flatpak update: $1"; else echo "FAIL flatpak update: $1"; F=1; fi; }
export GNUPGHOME=$S/gnupg; mkdir -m 700 "$GNUPGHOME"
key() { gpg --batch --quiet --passphrase '' --quick-generate-key "$1" rsa2048 sign never 2> /dev/null; gpg --export "$1" > "$S/$1.gpg"; }
key test; key other
site() { PUBLIC_KEY_FILE=$S/$1.gpg OUT=$S/$2 "$R/packaging/flatpak/site.sh" "$3" > "$S/site-$2.log" 2>&1 || { cat "$S/site-$2.log"; exit 1; }; }
ffmpeg -v error -f lavfi -i testsrc=s=320x180:r=24:d=60 -c:v libx264 -preset ultrafast "$S/clip.mkv" || exit 1
site test old "$R/build/flatpak/SyncBloom.flatpak"
# The newer one is the same app with another commit
newer() { local by; by=$(gpg --list-keys --with-colons "$1" | awk -F: '/^fpr/{print $10; exit}'); flatpak build-commit-from --force --no-update-summary --timestamp=NOW --src-repo="$S/old/site/repo" --gpg-homedir="$GNUPGHOME" --gpg-sign="$by" "$S/web/repo" "app/$ID/x86_64/master" > /dev/null &&
  flatpak build-update-repo --gpg-homedir="$GNUPGHOME" --gpg-sign="$by" "$S/web/repo" > /dev/null; }
cp -r "$S/old/site" "$S/web"
python3 -m http.server $port --bind 127.0.0.1 --directory "$S/web" > /dev/null 2>&1 & web=$!
sleep 1
# The base is the one of the build, it does not have to be downloaded again
export FLATPAK_USER_DIR=$S/flatpak; mkdir "$S/flatpak"
version() { flatpak info --user -c "$ID"; }
cp -r --reflink=auto "$R/build/flatpak/installed/." "$S/flatpak/"
flatpak uninstall --user --noninteractive "$ID" > /dev/null 2>&1
flatpak install --user --noninteractive "$S/web/SyncBloom.flatpakref" > "$S/install.log" 2>&1
ok "installs with one command from the page" "$(version > "$S/first" && echo 1)"
sleep 1; newer test; echo 99.0.10 > "$S/web/version.txt"
# The same start as always, only the page is the one of this test, and the button is clicked
cat > "$S/start.py" <<'P'
import sys; sys.path.insert(0, "/app/share/syncbloom"); page = sys.argv.pop(1)
from syncplay import updater; updater.FLATPAK_VERSION = page + "/version.txt"; updater.ORIGINS += (page,)
from syncplay.ui import look
checked = look.UpdateNote.checked
def then(self, release, error):
    checked(self, release, error); print("OFFERED", release and release.version, error, self.canUpdate, self.label.text(), flush=True)
    look.QtCore.QTimer.singleShot(4000, self.doButton.click)
look.UpdateNote.checked = then
updated = look.UpdateNote.updated
def done(self, result, error):
    print("UPDATED", error, getattr(error, "__cause__", None), flush=True); updated(self, result, error)
look.UpdateNote.updated = done
from syncplay import ep_client; ep_client.main()
P
H=$S/home/.var/app/$ID/config; mkdir -p "$H"; printf '[server_data]\nhost = 127.0.0.1\nport = 19185\n[client_settings]\nname = You\nroom = room\nforceguiprompt = False\n[general]\nlanguage = en\ncheckforupdatesautomatically = False\n' > "$H/syncbloom.ini"
cat > "$S/in.sh" <<'I'
/usr/lib/flatpak-portal --replace --no-idle-exit -v > "$S/portal.log" 2>&1 &
sleep 1; flatpak permission-set flatpak updates "$ID" yes  # The question that Flatpak asks is answered beforehand
python3 "$R/syncplayServer.py" --port 19185 --ipv4-only > /dev/null 2>&1 & sleep 1
flatpak run --user --filesystem="$S" --command=python3 "$ID" "$S/start.py" "$ADDRESS" "$S/clip.mkv" > "$S/app.log" 2>&1 & app=$!
for _ in {1..40}; do grep -q OFFERED "$S/app.log" && break; sleep 0.5; done; sleep 2; spectacle -b -n -f -o "$S/1-offer.png" 2> /dev/null
for _ in {1..40}; do kill -0 $app 2> /dev/null || break; sleep 0.5; done
kill -0 $app 2> /dev/null && echo "still open" > "$S/closed" || echo "closed" > "$S/closed"
sleep 6; flatpak ps --columns=application,commit > "$S/after"; spectacle -b -n -f -o "$S/2-after.png" 2> /dev/null; sleep 1
I
env -u DISPLAY -u WAYLAND_DISPLAY HOME="$S/home" XDG_RUNTIME_DIR="$run" KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1 KWIN_WAYLAND_NO_PERMISSION_CHECKS=1 \
  timeout -k 2 75 dbus-run-session kwin_wayland --virtual --width 1280 --height 800 --no-lockscreen --socket sbu --exit-with-session "bash $S/in.sh" 2> "$S/screen.log"
ok "the window offers it" "$(grep -q 'OFFERED 99.0.10 None True' "$S/app.log" && echo 1)"
ok "one click installs it" "$(grep -q 'UPDATED None' "$S/app.log" && [ "$(version)" != "$(cat "$S/first")" ] && echo 1)"
ok "the old one closes" "$(grep -qx closed "$S/closed" && echo 1)"
ok "and the new one opens by itself" "$(new=$(version); [ "$new" != "$(cat "$S/first")" ] && grep "$ID" "$S/after" | grep -q "${new:0:12}" && echo 1)"
newer other; before=$(version); flatpak -v update --user --noninteractive "$ID" > "$S/refused.log" 2>&1
ok "another signature is refused" "$([ "$(version)" = "$before" ] && grep -qiE 'signature|gpg|public key' "$S/refused.log" && echo 1)"
echo "Logs and pictures are in $S (can be deleted)"; exit $F
