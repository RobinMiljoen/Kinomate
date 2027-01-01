#!/bin/bash
# Tests the Flatpak on an invisible KDE screen, after packaging/flatpak/build.sh:  bash tests/flatpak.sh
# It has its own home folder, settings and room server: your own SyncBloom and StremBloom are not touched and may be open.
# Needs kwin_wayland, spectacle, ffmpeg, PySide6 and Twisted.
T=$(cd "$(dirname "$0")" && pwd); R=$(dirname "$T"); ID=io.github.robinmiljoen.SyncBloom; export T R ID
export FLATPAK_USER_DIR=$R/build/flatpak/installed PYTHONDONTWRITEBYTECODE=1
S=$(mktemp -d "$HOME/.cache/syncbloom-flatpak.XXXXXX") || exit 1; export S  # Not in /tmp: a Flatpak has its own
mkdir -p "$S/media" "$S/tests" "$S/bin" "$S/shots"
for n in clip clip2; do ffmpeg -v error -f lavfi -i testsrc=s=320x180:r=24:d=180 -f lavfi -i sine=d=180 -c:v libx264 -preset ultrafast -c:a aac "$S/media/$n.mkv" || exit 1; done
# inside.py runs in the Flatpak itself. mpv is in another place there, and pictures of the screen are made outside it
sed "s|/usr/bin/mpv|/app/bin/mpv|" "$T/inside.py" > "$S/tests/inside.py"
printf '#!/bin/sh\nfor last; do :; done\necho "$last" > "$S/shots/$(basename "$last")"\n' > "$S/bin/spectacle"; chmod +x "$S/bin/spectacle"
cat > "$S/listen.py" <<'P'
# A pretend StremBloom
import os, socket, sys
place = os.environ["XDG_RUNTIME_DIR"] + "/app/io.github.robinmiljoen.StremGlow"
os.makedirs(place, mode=0o700, exist_ok=True)
server = socket.socket(socket.AF_UNIX); server.bind(place + "/watched"); server.listen()
while True:
    connection = server.accept()[0]
    with connection, open(sys.argv[1], "a") as file:
        file.write(connection.makefile().readline()); connection.sendall(b"ok\n")
P
cat > "$S/tell.py" <<'P'
# In the Flatpak: can it reach StremBloom in the way SyncBloom does?
import sys; sys.path.insert(0, "/app/share/syncbloom")
from PySide6 import QtCore, QtNetwork; from syncplay import watched
app = QtCore.QCoreApplication([]); s = QtNetwork.QLocalSocket(); s.connectToServer(watched.getPlace())
print("connected", s.waitForConnected(3000)); s.write(b'{"id": "test"}\n'); s.waitForReadyRead(3000); print("answer", bytes(s.readAll()).decode().strip())
P
cat > "$S/in.sh" <<'I'
app() { flatpak run --user --env=HOME="$H" --env=XDG_CONFIG_HOME="$H/.config" --env=XDG_DATA_HOME="$H/data" --env=LANG=C.UTF-8 --filesystem="$S" "$@"; }
settings() { H=$S/home-$1; mkdir -p "$H/.config"; printf '[client_settings]\nforceguiprompt = False\n[general]\nlanguage = en\n' > "$H/.config/syncbloom.ini"; }
(while sleep 0.1; do for f in "$S"/shots/*.png; do [ -s "$f" ] || continue; p=$(cat "$f"); rm "$f"; spectacle -b -n -f -o "$p" 2> /dev/null & done; done) &
python3 "$S/listen.py" "$S/heard" &
port=19181
for h in wayland hdr; do
  python3 "$R/syncplayServer.py" --port $port --ipv4-only > /dev/null 2>&1 & sleep 1.5
  settings inside-$h
  app --env=S="$S" --env=PATH="$S/bin:/app/bin:/usr/bin" --command=python3 $ID "$S/tests/inside.py" /app/share/syncbloom $port "$S/picture-$h" "$S/media" $h > "$S/inside-$h.out" 2>&1; echo $? > "$S/inside-$h.code"
  port=$((port+1))
done
settings normal; app --command=python3 $ID "$S/tell.py" > "$S/tell.out" 2>&1
app --command=sh $ID -c 'echo "mpv $(command -v mpv)"; python3 -c "import ssl, OpenSSL, service_identity, certifi; print(\"secure connection ok\")"; ls /app/lib/codecs-extra /usr/lib/x86_64-linux-gnu/codecs-extra 2>/dev/null | head -3; mpv --no-config --vo=null --ao=null --frames=5 '"$S/media/clip.mkv" > "$S/parts.out" 2>&1
# The normal start, by a link, and then a second link for the SyncBloom that is open
python3 "$R/syncplayServer.py" --port $port --ipv4-only > /dev/null 2>&1 & sleep 1.5
(exec python3 "$T/friend.py" $port room "$S/friend.log" Sam < <(sleep 60)) > "$S/friend.out" 2>&1 &
app $ID -a 127.0.0.1:$port -n You -r room "$S/media/clip.mkv" > "$S/app.out" 2>&1 &
sleep 12; spectacle -b -n -f -o "$S/picture-normal.png" 2> /dev/null
timeout 15 flatpak run --user --env=HOME="$H" --env=XDG_CONFIG_HOME="$H/.config" --env=XDG_DATA_HOME="$H/data" $ID 'syncbloom://play?link=https%3A%2F%2Fa.example%2Fvideo.mkv' > "$S/second.out" 2>&1; echo $? > "$S/second.code"
sleep 2; spectacle -b -n -f -o "$S/picture-link.png" 2> /dev/null; sleep 1
flatpak ps --columns=application | grep -c "$ID" > "$S/open"
I
run=$(mktemp -d "/run/user/$(id -u)/syncbloom-flatpak.XXXX") || exit 1
clean() {
  for p in /proc/[0-9]*; do p=${p#/proc/}; [ "$p" = $$ ] && continue
    tr '\0' '\n' < "/proc/$p/environ" 2>/dev/null | grep -qxF "XDG_RUNTIME_DIR=$run" && kill "$p"; done 2>/dev/null
  sleep 1; fusermount3 -uz "$run/doc" 2>/dev/null; rm -rf "${run:?}"
}
trap clean EXIT
env -u DISPLAY -u WAYLAND_DISPLAY XDG_RUNTIME_DIR="$run" KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1 KWIN_WAYLAND_NO_PERMISSION_CHECKS=1 \
  timeout -k 2 170 dbus-run-session kwin_wayland --virtual --width 1280 --height 800 --no-lockscreen --socket sbf --exit-with-session "bash $S/in.sh" 2> "$S/screen.log"
F=0; ok() { if [ "$2" = 1 ]; then echo "ok   flatpak: $1"; else echo "FAIL flatpak: $1"; F=1; fi; }
for h in wayland hdr; do sed "s/inside:/flatpak, $h:/" "$S/inside-$h.out" | grep -E "^(ok|FAIL)|Traceback"
  ok "the video in the window, $h" "$(grep -q 'RESULT all right' "$S/inside-$h.out" && [ "$(cat "$S/inside-$h.code")" = 0 ] && ! grep -qE 'Traceback|Unhandled' "$S/inside-$h.out" && echo 1)"; done
ok "it reaches StremBloom" "$(grep -qx 'answer ok' "$S/tell.out" && grep -q '"test"' "$S/heard" && echo 1)"
ok "its own mpv plays, and the connection can be encrypted" "$(grep -qx 'mpv /app/bin/mpv' "$S/parts.out" && grep -q 'secure connection ok' "$S/parts.out" && grep -q 'End of file\|Video' "$S/parts.out" && echo 1)"
ok "it starts, and opens the video in the room" "$(grep -q '"You": {.*"file": {.*clip\.mkv' "$S/friend.log" && echo 1)"
ok "a link from another app goes to the SyncBloom that is open" "$([ "$(cat "$S/second.code")" = 0 ] && [ "$(cat "$S/open")" = 1 ] && echo 1)"
ok "no errors" "$(cat "$S"/{app,second,tell}.out | grep -q Traceback || echo 1)"
echo "Logs and pictures are in $S (can be deleted)"; exit $F
