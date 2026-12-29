#!/bin/bash
set -eu
cd "$(dirname "$0")"
export HOME=$(mktemp -d)
echo "Isolated HOME $HOME"
export XDG_DATA_HOME=$HOME/.local/share XDG_CONFIG_HOME=$HOME/.config XDG_STATE_HOME=$HOME/.local/state XDG_CACHE_HOME=$HOME/.cache XDG_RUNTIME_DIR=$HOME/runtime QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software XDG_CURRENT_DESKTOP=KDE XDG_CONFIG_DIRS="$HOME/.config/kdedefaults:/etc/xdg"
mkdir -m700 -p "$XDG_RUNTIME_DIR" "$XDG_CONFIG_HOME" "$XDG_DATA_HOME"
export SW_WIDTH=${SW_WIDTH:-1920} SW_HEIGHT=${SW_HEIGHT:-1080}
unset DISPLAY WAYLAND_DISPLAY SESSION_MANAGER DBUS_SESSION_BUS_ADDRESS
exec dbus-run-session -- bash -eu -c '
kwin_wayland --virtual --width "$SW_WIDTH" --height "$SW_HEIGHT" --socket sw-test >"$HOME/kwin.log" 2>&1 &
wm=$!
sleep 1
export QT_QPA_PLATFORM=wayland WAYLAND_DISPLAY=sw-test
/usr/lib/x86_64-linux-gnu/libexec/kactivitymanagerd >"$HOME/activities.log" 2>&1 &
act=$!
sleep 1
plasmashell --no-respawn >"$HOME/shell.log" 2>&1 &
pid=$!
trap "kill $pid $wm $act 2>/dev/null || true" EXIT
sleep 3
qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "print(JSON.stringify(screenGeometry(0))); print(panels().length)"
if [ -n "$1" ]; then bash "$1"; fi
' _ "${1:-}"
