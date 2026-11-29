#!/bin/bash
# Run inside the prepared disposable VM after the real interactive update.
set -euo pipefail
test "$(dpkg-query -W -f='${Version}' saffroncore-desktop)" = 1.1.0
test "$(dpkg-query -W -f='${db:Status-Status}' saffroncore-desktop)" = installed
grep -qx 'VERSION_ID="1.1"' /etc/os-release
grep -qx 'SAFFRONCORE_VERSION=1.1.0' /etc/saffroncore-release
grep -q 'org.saffroncore.Compass.desktop' /etc/dconf/db/saffroncore.d/00-desktop
grep -qx '# updater preservation test' /etc/xdg/autostart/org.saffroncore.Welcome.desktop
test "$(runuser -u pilot -- env DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus gsettings get org.gnome.desktop.interface clock-show-seconds)" = true
BACKUP=$(find /var/backups/saffroncore -mindepth 1 -maxdepth 1 -type d -name 'desktop-*' | sort | tail -n 1)
test -n "$BACKUP"
test "$(cat "$BACKUP/previous-version.txt")" = 1.0.0
grep -qx '# updater preservation test' "$BACKUP/files/etc/xdg/autostart/org.saffroncore.Welcome.desktop"
grep -qx 'SAFFRONCORE_VERSION=1.0.0' "$BACKUP/files/etc/saffroncore-release"
grep -q 'Update complete' "$BACKUP/update.log"
test "$(stat -c %a "$BACKUP")" = 700
test -z "$(dpkg --audit)"
printf 'PASS: offline 1.0 → 1.1, release markers, new defaults, personal preference, edited conffile, backup and clean package state\n'
printf 'Backup: %s\n' "$BACKUP"
