#!/bin/bash
# Disposable VM only, after graphical login.
set -euo pipefail
user=${1:-pilot}
app=${2:-home}
uid=$(id -u "$user")
case $app in
home) command=(saffroncore-welcome) ;;
devices|session|packages|widgets|taskbar|productivity|appearance|search|security|hardware|shortcuts) command=(saffroncore-welcome "--page=$app") ;;
ask) command=(saffroncore-compass) ;;
updates) command=(saffroncore-system-update) ;;
online) command=(python3 /usr/share/saffroncore-recovery-update/online_app.py) ;;
notes) command=(saffroncore-notes) ;;
provider) command=(python3 /var/tmp/productivity-provider.py) ;;
media) command=(python3 /var/tmp/mpris-fixture.py) ;;
package) command=(xdg-open /var/tmp/saffroncore-local-package-qa/saffroncore-qa-local_1.0_all.deb) ;;
*) exit 2 ;;
esac
runuser -u "$user" -- env XDG_CURRENT_DESKTOP=GNOME XDG_RUNTIME_DIR="/run/user/$uid" WAYLAND_DISPLAY=wayland-0 DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" "${command[@]}" >"/tmp/saffroncore-$app-ui.log" 2>&1 </dev/null &
