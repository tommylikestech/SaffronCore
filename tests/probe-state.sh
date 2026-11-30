#!/bin/bash
set -euo pipefail
test_user=${1:-pilot}
test_uid=$(id -u "$test_user")
runuser -u "$test_user" -- env DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$test_uid/bus" python3 /var/tmp/read-shell-probe.py
