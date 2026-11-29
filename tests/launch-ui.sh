#!/bin/bash
# Disposable VM only, after graphical login.
set -euo pipefail
user=${1:-pilot}
app=${2:-home}
uid=$(id -u "$user")
case $app in
home) command=(saffron-welcome) ;;
ask) command=(saffron-compass) ;;
updates) command=(saffron-system-update) ;;
online) command=(python3 /usr/share/saffron-recovery-update/online_app.py) ;;
*) exit 2 ;;
esac
runuser -u "$user" -- env XDG_RUNTIME_DIR="/run/user/$uid" WAYLAND_DISPLAY=wayland-0 DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" "${command[@]}" >"/tmp/saffron-$app-ui.log" 2>&1 </dev/null &
