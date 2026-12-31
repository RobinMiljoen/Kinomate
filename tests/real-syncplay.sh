#!/bin/bash
# The original Syncplay 1.7.6 and SyncBloom together in one room, with real mpv, about 1 minute. Prints what both did.
T=$(cd "$(dirname "$0")" && pwd); R=$(dirname "$T"); export S=$(mktemp -d /tmp/syncbloom-real-XXXXXX); mkdir "$S/media" "$S/sam" "$S/robin"
git -C "$R" archive 993232a | tar -x -C "$S/sam" || exit 1
cp -r "$R/syncplay" "$S/robin/"; export QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1
for n in clip clip2; do ffmpeg -v error -f lavfi -i testsrc=s=320x180:r=24:d=180 -f lavfi -i sine=d=180 -c:v libx264 -preset ultrafast -c:a aac "$S/media/$n.mkv" & done; wait
python "$S/sam/syncplayServer.py" --port 19110 --ipv4-only > /dev/null 2>&1 & P=$!; python "$T/web.py" & Q=$!; sleep 1; W=''
export START=$(date +%s.%N)
for n in sam robin; do H=$S/home-$n; mkdir -p "$H/.config"; printf '[client_settings]\nforceguiprompt = False\n[general]\nlanguage = en\ncheckforupdatesautomatically = False\n' | tee "$H/.config/syncplay.ini" > "$H/.config/syncbloom.ini"
(cd "$H" && HOME=$H XDG_CONFIG_HOME=$H/.config timeout 65 python "$T/real-syncplay.py" "$S/$n" 19110 $n "$S/$n.log" "$S/media" > "$S/$n.out" 2>&1) & W="$W $!"; done
wait $W; kill $P $Q; sort -n -s -k1,1 <(grep -E '^ *[0-9]' "$S/sam.log") <(grep -E '^ *[0-9]' "$S/robin.log"); sed -n '/^CHAT/,$p' "$S/robin.log"; grep -hE -A12 'FAIL|Traceback' "$S"/{sam,robin}.{log,out}; echo "Logs: $S (can be deleted)"
