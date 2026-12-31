#!/bin/bash
# Runs a command on an invisible KDE screen, apart from the real desktop: screen.sh <folder for its files> <command...>
# With OLDSCREEN=1 the program sees an X11 screen instead of Wayland.
O=$1; shift; mkdir -p "$O"; RUN=$(mktemp -d "/run/user/$(id -u)/syncbloom-test.XXXX") || exit 1
export XDG_RUNTIME_DIR=$RUN KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1 KWIN_WAYLAND_NO_PERMISSION_CHECKS=1
[ -n "$OLDSCREEN" ] && export QT_QPA_PLATFORM=xcb || export QT_QPA_PLATFORM=wayland
printf '%q ' "$@" > "$O/command"
stop() { for p in /proc/[0-9]*; do p=${p#/proc/}; [ "$p" = $$ ] && continue; tr '\0' '\n' < "/proc/$p/environ" 2>/dev/null | grep -qxF "XDG_RUNTIME_DIR=$RUN" && kill "$p" 2>/dev/null; done; }
trap 'stop 2>/dev/null; sleep 0.5; rm -rf "$RUN"' EXIT
QT_QPA_PLATFORM='' timeout -k 2 60 dbus-run-session kwin_wayland --virtual --width ${WIDTH:-1280} --height ${HEIGHT:-800} --no-lockscreen --socket syncbloom ${OLDSCREEN:+--xwayland} \
    --exit-with-session "env QT_QPA_PLATFORM=$QT_QPA_PLATFORM bash -c 'bash \"$O/command\" > \"$O/out\" 2>&1; echo \$? > \"$O/code\"'" 2> "$O/screen.log"
