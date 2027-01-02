#!/bin/bash
# Tests SyncBloom next to the original Syncplay it is built on, about 2 minutes:  bash tests/test.sh
# No window, no sound, a private server on this PC and a pretend friend. Your own settings are not touched.
# Needs mpv, ffmpeg, git, PySide6 and Twisted, and KDE's kwin_wayland for the invisible screen of the glow test.
T=$(cd "$(dirname "$0")" && pwd); R=$(dirname "$T"); export S=$(mktemp -d /tmp/syncbloom-test-XXXXXX); mkdir "$S/media" "$S/stock" "$S/proto"; export PYTHONDONTWRITEBYTECODE=1
git -C "$R" archive 993232a | tar -x -C "$S/stock" || exit 1  # Syncplay 1.7.6
cp -r "$R/syncplay" "$R/syncplayClient.py" "$S/proto/"
sed -i "s|^API = .*|API = 'https://127.0.0.1:9'|" "$S/proto/syncplay/updater.py" "$S/proto/syncplay/videoprogram.py"  # No test asks GitHub, that allows 60 questions an hour
F=0
python "$T/names.py" "$S/proto" || F=1
python "$T/oldname.py" "$S/proto" || F=1
python "$T/catchup.py" "$S/proto" || F=1
python "$T/player.py" "$S/proto" || F=1
python "$T/links.py" "$S/proto" || F=1
mkdir "$S/watched"; timeout 60 python "$T/watched.py" "$S/proto" "$S/watched" || F=1
python "$T/vlc.py" "$S/proto" || F=1
python "$T/videoprogram.py" "$S/proto" || F=1
for m in "" updates page; do python "$T/update.py" "$R" $m || F=1; done
for m in join settings close; do mkdir -p "$S/start-$m/.config"; (cd "$S/start-$m" && HOME=$PWD XDG_CONFIG_HOME=$PWD/.config python "$T/start.py" "$S/proto" "$S/start-$m" $m > out.txt 2>&1) & done; wait
cat "$S"/start-*/out.txt; grep -qE "FAIL|Timeout|Traceback" "$S"/start-*/out.txt && F=1; [ "$(cat "$S"/start-*/out.txt | grep -c "^ok")" = 9 ] || { echo "FAIL not every start window test ran"; F=1; }
for n in clip clip2; do ffmpeg -v error -f lavfi -i testsrc=s=320x180:r=24:d=180 -f lavfi -i sine=d=180 -c:v libx264 -preset ultrafast -c:a aac "$S/media/$n.mkv" & done; wait
python "$T/hang.py" "$S/stock" 2>/dev/null & python "$T/hang.py" "$S/proto" 2>/dev/null > "$S/hang.txt" & H=$!
P=''; for x in 18973 18974 18975 18976 18977 18978 18980 18981 18982 18983 18984 18985 18986 18987 18988 18989; do python "$S/stock/syncplayServer.py" --port $x --ipv4-only > /dev/null 2>&1 & P="$P $!"; done
python "$T/web.py" & P="$P $!"; sleep 1.5; W=$H
bash "$T/run-one.sh" driver.py "$S/proto" 18973 closing & W="$W $!"; bash "$T/run-one.sh" driver.py "$S/proto" 18974 stress & W="$W $!"
bash "$T/run-one.sh" msgs.py "$S/stock" 18975 messages-original & W="$W $!"; bash "$T/run-one.sh" msgs.py "$S/proto" 18976 messages-new & W="$W $!"
bash "$T/run-one.sh" window.py "$S/proto" 18977 window & W="$W $!"
python "$T/reconnect.py" "$S/proto" "$S" > "$S/reconnect.txt" & R2=$!
wait $W; bash "$T/glow.sh" "$S/proto" 18988 > "$S/glow.txt" 2>&1 & G=$!
if command -v kwin_wayland > /dev/null; then I=''; x=19011
for h in wayland x11 hdr; do H=$S/inside-$h; mkdir -p "$H/.config"; printf '[client_settings]\nforceguiprompt = False\n[general]\nlanguage = en\ncheckforupdatesautomatically = False\n' > "$H/.config/syncbloom.ini"
python "$S/stock/syncplayServer.py" --port $x --ipv4-only > /dev/null 2>&1 & P="$P $!"
(sleep 1; cd "$H"; HOME=$H XDG_CONFIG_HOME=$H/.config OLDSCREEN=$([ $h = x11 ] && echo 1) bash "$T/screen.sh" "$H" python "$T/inside.py" "$S/proto" $x "$H/picture" "$S/media" $h) & I="$I $!"; x=$((x+1)); done; wait $I
for h in wayland x11 hdr; do sed "s/inside:/inside, $h:/" "$S/inside-$h/out" | grep -E "^(ok|FAIL)|Traceback"; grep -q "RESULT all right" "$S/inside-$h/out" && [ "$(cat "$S/inside-$h/code")" = 0 ] && ! grep -qE "Traceback|Unhandled" "$S/inside-$h/out" || { echo "FAIL inside, $h: see $S/inside-$h/out"; F=1; }; done
I=''; for h in wayland x11; do H=$S/hands-$h; mkdir -p "$H/.config"; printf '[client_settings]\nforceguiprompt = False\n[general]\nlanguage = en\ncheckforupdatesautomatically = False\n' > "$H/.config/syncbloom.ini"
python "$S/stock/syncplayServer.py" --port $x --ipv4-only > /dev/null 2>&1 & P="$P $!"
(sleep 1; cd "$H"; HOME=$H XDG_CONFIG_HOME=$H/.config OLDSCREEN=$([ $h = x11 ] && echo 1) bash "$T/screen.sh" "$H" python "$T/hands.py" "$S/proto" $x "$H/picture") & I="$I $!"; x=$((x+1)); done; wait $I
for h in wayland x11; do sed "s/hands:/hands, $h:/" "$S/hands-$h/out" | grep -E "^(ok|FAIL)|Traceback"; grep -q "RESULT all right" "$S/hands-$h/out" && [ "$(cat "$S/hands-$h/code")" = 0 ] && [ "$(grep -c "^ok" "$S/hands-$h/out")" = 28 ] && ! grep -qE "Traceback|Unhandled|mpv did not" "$S/hands-$h/out" || { echo "FAIL hands, $h: see $S/hands-$h/out"; F=1; }; done
else echo "NOT TESTED: the video inside the window, that needs kwin_wayland and spectacle"; fi
wait $R2 || F=1; cat "$S/reconnect.txt"
H=$S/home-outside; mkdir -p "$H/.config"; printf '[general]\nlanguage = en\ncheckforupdatesautomatically = False\n' > "$H/.config/syncbloom.ini"
(cd "$H"; HOME=$H XDG_CONFIG_HOME=$H/.config QT_QPA_PLATFORM=offscreen timeout 90 python "$T/outside.py" "$S/proto" /usr/bin/mpv 18989 "$S/outside" "$S/media" > "$S/outside.out" 2>&1; echo "outside exit $?" > "$S/outside.code") & OUT=$!
L=''; x=18980
for h in file list file-unknown file-cut list-unknown paste dead stremio-closed; do H=$S/home-late-$h; mkdir -p "$H/.config"; printf '[client_settings]\nforceguiprompt = False\n[general]\nlanguage = en\ncheckforupdatesautomatically = False\n' > "$H/.config/syncbloom.ini"
(cd "$H"; HOME=$H XDG_CONFIG_HOME=$H/.config QT_QPA_PLATFORM=offscreen timeout 40 python "$T/late.py" "$S/proto" /usr/bin/mpv $x "$S/late-$h" "$S/media" $h > "$S/late-$h.out" 2>&1; echo "late-$h exit $?" > "$S/late-$h.code") & L="$L $!"; x=$((x+1)); done; wait $L; wait $G || F=1; cat "$S/glow.txt"
wait $OUT; cut -c8- "$S/outside.log" | grep -E "^(ok|FAIL)"; [ "$(cat "$S/outside.code")" = "outside exit 0" ] && grep -q "RESULT all right" "$S/outside.log" && ! grep -qE "Traceback|Unhandled" "$S/outside.out" || { echo "FAIL links from other apps, see $S/outside.out"; F=1; }
cut -c8- "$S"/late-*.log | grep -E "^(ok|FAIL)"; [ "$(cat "$S"/late-*.log | grep -c "RESULT all right")" = 8 ] || { echo "FAIL joining late"; F=1; }
for r in 1 2; do for i in 1 2 3 4; do H=$S/home-close$i; mkdir -p "$H/.config"; printf '[client_settings]\nforceguiprompt = False\n[general]\nlanguage = en\ncheckforupdatesautomatically = False\n' > "$H/.config/syncbloom.ini"
(cd "$H"; HOME=$H XDG_CONFIG_HOME=$H/.config QT_QPA_PLATFORM=offscreen timeout -k 2 20 python "$T/close.py" "$S/proto" 18978 "$S/media" > "$S/close-$r$i.out" 2>&1; echo "close-$r$i exit $?" > "$S/close-$r$i.code") & done; wait $(jobs -p | grep -vxF "$(echo $P | tr ' ' '\n')"); done; kill $P
[ "$(cat "$S"/{closing,stress,messages-new,window,close-*,late-*}.code | grep -c "exit 0$")" = 20 ] && echo "ok   no crash, 20 times to the very end" || { echo "FAIL a crash or a wrong end:"; grep -hv "exit 0$" "$S"/*.code; F=1; }
python "$T/check.py" "$S" || F=1
grep -q 'stuck for 0\.' "$S/hang.txt" && echo "ok   no freeze when mpv dies" || { echo "FAIL freeze when mpv dies"; F=1; }
grep -lE 'Traceback|Unhandled' "$S"/{closing,stress,messages-new,window,close-*,late-*}.out && { echo "FAIL errors, see the files above"; F=1; }
echo "Logs are in $S (can be deleted)"; exit $F
