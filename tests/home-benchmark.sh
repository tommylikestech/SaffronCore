#!/bin/bash
set -euo pipefail
test "$(cat /sys/class/dmi/id/sys_vendor)" = QEMU
test_user=${1:-pilot}
test_uid=$(id -u "$test_user")
for sample in 1 2 3; do
    runuser -u "$test_user" -- env XDG_RUNTIME_DIR="/run/user/$test_uid" WAYLAND_DISPLAY=wayland-0 DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$test_uid/bus" python3 /var/tmp/home-benchmark.py
done
