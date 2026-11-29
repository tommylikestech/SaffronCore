#!/bin/bash
# DESTRUCTIVE FIXTURE: disposable SaffronCore VM ONLY. Never run on a laptop.
set -euo pipefail
stage=${1:?Use prepare, verify, interrupt, or verify-retry}
bundle='/home/pilot/Downloads/Folder With Spaces/SaffronCore-1.1-Repair'
user_run() { runuser -u pilot -- env HOME=/home/pilot DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus "$@"; }
case "$stage" in
prepare)
    test "$(dpkg-query -W -f='${Version}' saffroncore-desktop)" = 1.0.0
    install -d -o pilot -g pilot '/home/pilot/Downloads/Folder With Spaces'
    python3 -m zipfile -e /tmp/SaffronCore-1.1-Repair.zip '/home/pilot/Downloads/Folder With Spaces'
    chown -R pilot:pilot '/home/pilot/Downloads/Folder With Spaces'
    # ZIP extraction may lose executable modes: every entry must still run with sh/bash.
    chmod 644 "$bundle/"*.sh
    user_run sh "$bundle/CHECK.sh"
    mv "$bundle/saffroncore-desktop_1.1.0_all.deb" "$bundle/held.deb"
    if user_run sh "$bundle/CHECK.sh" >/tmp/missing-file.log 2>&1; then exit 1; fi
    grep -q 'incomplete or damaged' /tmp/missing-file.log
    mv "$bundle/held.deb" "$bundle/saffroncore-desktop_1.1.0_all.deb"
    cp "$bundle/saffroncore-desktop_1.1.0_all.deb" /tmp/good.deb
    printf damaged >> "$bundle/saffroncore-desktop_1.1.0_all.deb"
    if user_run sh "$bundle/CHECK.sh" >/tmp/damaged-file.log 2>&1; then exit 1; fi
    grep -q 'FAILED' /tmp/damaged-file.log
    cp /tmp/good.deb "$bundle/saffroncore-desktop_1.1.0_all.deb"
    test ! -d /var/backups/saffroncore
    printf '\n# updater preservation test\n' >> /etc/xdg/autostart/org.saffroncore.Welcome.desktop
    user_run gsettings set org.gnome.desktop.interface clock-show-seconds true
    rm -- /etc/dconf/profile/user /usr/share/saffroncore/welcome.py
    printf 'PASS: extracted ZIP, spaces, missing execute bits, non-root check, missing and damaged bundle rejection\n'
    ;;
verify)
    test "$(dpkg-query -W -f='${Version}' saffroncore-desktop)" = 1.1.0
    test "$(dpkg-query -W -f='${db:Status-Status}' saffroncore-desktop)" = installed
    test -s /etc/dconf/profile/user
    test -s /usr/share/saffroncore/welcome.py
    grep -qx '# updater preservation test' /etc/xdg/autostart/org.saffroncore.Welcome.desktop
    test "$(user_run gsettings get org.gnome.desktop.interface clock-show-seconds)" = true
    grep -qx 'SAFFRONCORE_VERSION=1.1.0' /etc/saffroncore-release
    test -z "$(dpkg --audit)"
    user_run sh "$bundle/DIAGNOSE.sh"
    printf 'PASS: upgrade, missing config and app restored, edited config and user preference retained, diagnostic generated\n'
    ;;
interrupt)
    dpkg --unpack "$bundle/saffroncore-desktop_1.1.0_all.deb"
    test "$(dpkg-query -W -f='${db:Status-Status}' saffroncore-desktop)" = unpacked
    cp /usr/lib/os-release.debian /usr/lib/os-release
    grep -qx 'ID=debian' /etc/os-release
    if user_run sh "$bundle/CHECK.sh" >/tmp/interrupted-check.log 2>&1; then exit 1; fi
    printf 'PASS: interrupted unpacked package with Debian identity reproduced\n'
    ;;
verify-retry)
    test "$(dpkg-query -W -f='${db:Status-Status}' saffroncore-desktop)" = installed
    grep -qx 'ID=saffroncore' /etc/os-release
    test -z "$(dpkg --audit)"
    test -s /etc/dconf/profile/user
    printf 'PASS: interrupted package and identity repaired; package database clean\n'
    ;;
*) exit 2 ;;
esac
