#!/bin/bash
# Used by test.sh: glow.sh <source folder> <port>. Runs glow.py on an invisible KDE screen, never on your own.
# Needs kwin_wayland. S is the folder of test.sh, with the clips in S/media.
T=$(cd "$(dirname "$0")" && pwd)
ffmpeg -v error -f lavfi -i testsrc=s=320x180:r=24:d=60 -vf setparams=color_primaries=bt2020:color_trc=smpte2084:colorspace=bt2020nc -c:v libx264 -preset ultrafast -pix_fmt yuv420p10le "$S/media/hdr.mkv" || exit 1
ffmpeg -v error -i "$S/media/clip.mkv" -t 60 -c copy -metadata 'title=My ${path} film' "$S/media/tagged.mkv" || exit 1
cp "$S/media/clip.mkv" "$S/media/a \${filename} \$x }{y.mkv"
for h in glow glow-old; do mkdir -p "$S/home-$h/.config/glow"; printf '[client_settings]\nforceguiprompt = False\n[general]\nlanguage = en\ncheckforupdatesautomatically = False\n' > "$S/home-$h/.config/syncbloom.ini"; done
# The older way, as a line in the settings. Its shader has another name, so it shows if mpv still reads it
C=$S/home-glow-old/.config/glow
cp "$1/syncplay/resources/anime-glow.glsl" "$C/old.glsl"
printf 'vo=gpu-next\ntarget-trc=pq\nglsl-shaders-append=%s/old.glsl\n' "$C" > "$C/glow.conf"
printf "[client_settings]\nforceguiprompt = False\nperplayerarguments = {'/usr/bin/mpv': ['--include=%s/glow.conf']}\n[general]\nlanguage = en\ncheckforupdatesautomatically = False\n" "$C" > "$S/home-glow-old/.config/syncbloom.ini"
run=$(mktemp -d "/run/user/$(id -u)/syncbloom-glow.XXXXXX") || exit 1
WEBPORT=21473 python "$T/web.py" & web=$!
cat > "$S/glow-in.sh" <<X
[ "\$WAYLAND_DISPLAY" = syncbloom-glow ] || { echo "FAIL not on the invisible screen"; exit 1; }
unset DISPLAY
for p in "main glow" "again glow" "old glow-old"; do
  set -- \$p
  H=$S/home-\$2; cd \$H && HOME=\$H XDG_CONFIG_HOME=\$H/.config XDG_DATA_HOME=\$H/data XDG_CACHE_HOME=\$H/cache QT_QPA_PLATFORM=offscreen \\
    timeout 110 python "$T/glow.py" "$1" $2 "$S/media" "$S/glow-\$1.log" \$1 > "$S/glow-\$1.out" 2>&1
  echo "glow-\$1 exit \$?" > "$S/glow-\$1.code"
done
X
env -u DISPLAY -u WAYLAND_DISPLAY XDG_RUNTIME_DIR="$run" timeout -k 5 300 dbus-run-session kwin_wayland --virtual --width 1280 --height 800 \
    --no-lockscreen --socket syncbloom-glow --exit-with-session "bash $S/glow-in.sh" > "$S/glow-kwin.log" 2>&1
kill $web
# What the session bus started for this screen only
for p in /proc/[0-9]*; do
  p=${p#/proc/}; [ "$p" = $$ ] && continue
  if tr '\0' '\n' < "/proc/$p/environ" | grep -qxF "XDG_RUNTIME_DIR=$run"; then kill "$p" 2>/dev/null; fi
done 2>/dev/null  # Most are not ours to read
sleep 0.5; fusermount3 -uz "$run/doc" 2>/dev/null; rm -rf "${run:?}"
cut -c8- "$S"/glow-{main,again,old}.out | grep -E "^(ok|FAIL)"
[ "$(cat "$S"/glow-{main,again,old}.out | grep -c "RESULT all right")" = 3 ] && [ "$(cat "$S"/glow-*.code | grep -c "exit 0$")" = 3 ] && ! grep -q Traceback "$S"/glow-{main,again,old}.out || { echo "FAIL glow, see $S/glow-*.out"; exit 1; }
