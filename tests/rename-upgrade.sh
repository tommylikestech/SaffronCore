#!/bin/bash
# Destructive QA fixture: disposable legacy-installed VM only.
set -euo pipefail
case "${1:?prepare or verify}" in
prepare)
    test "$(dpkg-query -W -f='${db:Status-Status}' saffron-desktop)" = installed
    test "$(dpkg-query -W -f='${db:Status-Status}' saffroncore-recovery-update)" = installed
    printf '\n# rename preservation fixture\n' >> /etc/xdg/autostart/org.saffron.Welcome.desktop
    mkdir -p /home/pilot/.local/share/saffron
    printf '{"notes":[{"id":"rename-test","text":"My notes survive the new name"}],"tasks":[{"text":"Keep my data","done":true}]}\n' > /home/pilot/.local/share/saffron/notes.json
    chown -R pilot:pilot /home/pilot/.local/share/saffron
    sha256sum /home/pilot/.local/share/saffron/notes.json | cut -d' ' -f1 > /var/tmp/rename-notes.sha256
    runuser -u pilot -- env XDG_RUNTIME_DIR=/run/user/1000 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus dconf write /org/gnome/shell/extensions/saffron/show-desktop-cards false
    ln -s /var/lib/PackageKit/prepared-update /system-update
    if saffroncore-system-update --prepare >/tmp/rename-foreign-marker.log 2>&1; then exit 1; fi
    test "$(readlink /system-update)" = /var/lib/PackageKit/prepared-update
    rm /system-update
    if runuser -u pilot -- /usr/libexec/saffroncore-offline-update prepare >/tmp/rename-nonroot.log 2>&1; then exit 1; fi
    saffroncore-system-update --prepare
    saffroncore-system-update --cancel
    saffroncore-system-update --prepare
    rm /tmp/saffroncore-recovery-update.deb
    echo 'PASS: legacy platform accepted, authorization enforced, foreign marker preserved, prepare/cancel and source independence'
    ;;
verify)
    python3 - <<'PY'
import json
from pathlib import Path
s=json.loads(Path('/var/lib/saffroncore-offline-update/status.json').read_text())
assert s['phase'] == 'complete', s
assert s['boot_id'] != Path('/proc/sys/kernel/random/boot_id').read_text().strip()
assert 'PRETTY_NAME="SaffronCore Version 1 First Release"' in Path('/etc/os-release').read_text()
print(s['message'])
PY
    test "$(dpkg-query -W -f='${Version}' saffroncore-desktop)" = 1.2.10
    test -z "$(dpkg --audit)"
    for old in saffron-desktop saffron-recovery-update; do
        test "$(dpkg-query -W -f='${db:Status-Status}' "$old" 2>/dev/null || true)" != installed
    done
    grep -qx '# rename preservation fixture' /etc/xdg/autostart/org.saffroncore.Welcome.desktop
    test ! -e /etc/xdg/autostart/org.saffron.Welcome.desktop
    test ! -L /etc/system-update
    test "$(dpkg-divert --listpackage /usr/lib/os-release)" = saffroncore-desktop
    test -s /usr/lib/os-release.saffroncore-debian
    test ! -e /usr/lib/os-release.debian
    test "$(plymouth-set-default-theme)" = saffroncore
    echo 'PASS: renamed packages installed, old packages/conffiles removed, modified configuration retained, diversion and boot theme correct'
    ;;
*) exit 2 ;;
esac
