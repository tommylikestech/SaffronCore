#!/bin/bash
set -euo pipefail
user=${1:-pilot}
uid=$(id -u "$user")
for script in notes-storage.py signature-settings.py; do
    runuser -u "$user" -- env XDG_RUNTIME_DIR="/run/user/$uid" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" python3 "/var/tmp/$script"
done
