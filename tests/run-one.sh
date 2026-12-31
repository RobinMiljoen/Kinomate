#!/bin/bash
# Used by test.sh: run-one.sh <driver.py, msgs.py or window.py> <source folder> <port> <name>
T=$(cd "$(dirname "$0")" && pwd); H=$S/home-$4; mkdir -p "$H/.config" "$H/.cache" "$H/.local/share"
export HOME=$H XDG_CONFIG_HOME=$H/.config XDG_DATA_HOME=$H/.local/share XDG_CACHE_HOME=$H/.cache QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1 LANG=C.UTF-8
printf '[client_settings]\nforceguiprompt = False\n[general]\nlanguage = en\ncheckforupdatesautomatically = False\n' | tee "$H/.config/syncplay.ini" > "$H/.config/syncbloom.ini"
cd "$H" || exit 1
if [ "$1" = msgs.py ] || [ "$1" = window.py ]; then A=("$S/$4" "$S/media"); else A=(room "$S/media/clip.mkv" "http://127.0.0.1:21470/0123456789abcdef0123456789abcdef01234567/0" "$S/$4"); fi
timeout 70 python "$T/$1" "$2" /usr/bin/mpv "$3" "${A[@]}" > "$S/$4.out" 2>&1; C=$?; echo "$4 exit $C" | tee "$S/$4.code"
