#!/bin/bash
# Disposable installed VM only. Input is a verified ordinary HTTPS download.
# Copy it into /tmp/ota again after reboot, since /tmp is cleared at boot.
set -euo pipefail
helper=/usr/libexec/saffroncore-online-install
expected=${2:-1.2.8}
expected_updater=${3:-$expected-1}
case ${1:?prepare or verify} in
prepare)
    before=$(dpkg-query -W -f='${Version}' saffroncore-recovery-update)
    before_desktop=$(dpkg-query -W -f='${Version}' saffroncore-desktop)
    mkdir -p /tmp/ota-bad
    cp /tmp/ota/releases.txt /tmp/ota/channel.txt /tmp/ota-bad/
    printf damaged > /tmp/ota-bad/update.deb
    if "$helper" /tmp/ota-bad >/tmp/ota-reject.log 2>&1; then exit 1; fi
    grep -q 'checksum mismatch' /tmp/ota-reject.log
    rm /tmp/ota-bad/update.deb
    mkfifo /tmp/ota-bad/update.deb
    if timeout 5 "$helper" /tmp/ota-bad >/tmp/ota-fifo.log 2>&1; then exit 1; fi
    grep -q 'regular file' /tmp/ota-fifo.log
    test "$(dpkg-query -W -f='${Version}' saffroncore-recovery-update)" = "$before"
    "$helper" /tmp/ota
    test "$(dpkg-query -W -f='${Version}' saffroncore-recovery-update)" = "$expected_updater"
    test "$(dpkg-query -W -f='${Version}' saffroncore-desktop)" = "$before_desktop"
    test -L /etc/system-update
    pkcon offline-cancel
    test "$(readlink /etc/system-update)" = /var/lib/saffroncore-offline-update/pending
    echo 'PASS: damaged and nonregular input rejected before mutation; verified online package installed and offline phase prepared'
    ;;
verify)
    test "$(dpkg-query -W -f='${Version}' saffroncore-desktop)" = "$expected"
    test ! -L /system-update
    test ! -L /etc/system-update
    test -z "$(dpkg --audit)"
    if [[ $(cat /etc/X11/default-display-manager) == /usr/bin/sddm ]]; then
        systemctl is-active --quiet sddm.service
    else
        systemctl is-active --quiet gdm.service
    fi
    python3 -c 'import json; s=json.load(open("/var/lib/saffroncore-offline-update/status.json")); assert s["phase"]=="complete"; print(s)'
    if "$helper" /tmp/ota >/tmp/ota-replay.log 2>&1; then exit 1; fi
    grep -q 'already been applied' /tmp/ota-replay.log
    echo 'PASS: online update completed actual offline boot; replay rejected; normal desktop startup and clean package database'
    ;;
*) exit 2 ;;
esac
