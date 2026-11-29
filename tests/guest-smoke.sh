#!/usr/bin/env bash
# Run as root inside a booted test VM, after the graphical user logs in.
set -euo pipefail
TEST_USER=${1:-saffroncore}
TEST_UID=$(id -u "$TEST_USER")
export LC_ALL=C
grep -qx 'ID=saffroncore' /etc/os-release
test "$(systemctl get-default)" = graphical.target
systemctl is-active --quiet gdm.service NetworkManager.service power-profiles-daemon.service
test -L /etc/systemd/system/display-manager.service
test "$(stat -c %a /tmp)" = 1777
test "$(stat -c %a /usr/share/saffroncore/welcome.py)" = 644
test -r /usr/share/doc/saffroncore-desktop/copyright
test "$(cat /sys/block/zram0/disksize)" -gt 0
for package in intel-microcode amd64-microcode intel-media-va-driver-non-free mesa-vulkan-drivers; do
    test "$(dpkg-query -W -f='${db:Status-Status}' "$package")" = installed
done
for uuid in 'saffroncore@saffroncore.local' 'blur-my-shell@aunetx' 'ubuntu-appindicators@ubuntu.com'; do
    runuser -u "$TEST_USER" -- env DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$TEST_UID/bus" \
        gnome-extensions info "$uuid" | grep -q 'State: ACTIVE'
done
desktop-file-validate /usr/share/applications/org.saffroncore.Welcome.desktop
desktop-file-validate /usr/share/applications/org.saffroncore.Compass.desktop
if [[ -e /usr/share/applications/calamares-install-debian.desktop ]]; then
    desktop-file-validate /usr/share/applications/calamares-install-debian.desktop
fi
python3 -c 'import json,subprocess; d=json.loads(subprocess.check_output(["saffroncore-diagnostics"])); assert d["vendor"] in ("AMD", "Intel"); assert d["memory_gib"] > 0; print(d["vendor"], d["kernel"], d["session"])'
printf 'PASS: identity, graphical boot, services, permissions, zram, three extensions, launcher, hardware diagnostics\n'
