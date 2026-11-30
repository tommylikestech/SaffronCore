#!/bin/bash
set -euo pipefail
test "$(cat /sys/class/dmi/id/sys_vendor)" = QEMU
test_user=${1:-pilot}
test_uid=$(id -u "$test_user")
directory="/home/$test_user/.local/share/gnome-shell/extensions/saffroncore-test@local"
install -d -o "$test_user" -g "$test_user" "$directory"
install -m 644 -o "$test_user" -g "$test_user" /var/tmp/shell-probe.js "$directory/extension.js"
printf '%s\n' '{"uuid":"saffroncore-test@local","name":"Disposable VM probe","description":"Read-only test state; never shipped","shell-version":["48"],"session-modes":["user","unlock-dialog"]}' > "$directory/metadata.json"
chown "$test_user:$test_user" "$directory/metadata.json"
runuser -u "$test_user" -- env DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$test_uid/bus" python3 - <<'PY'
from gi.repository import Gio
s=Gio.Settings.new('org.gnome.shell')
values=s.get_strv('enabled-extensions')
if 'saffroncore-test@local' not in values:
 s.set_strv('enabled-extensions',values+['saffroncore-test@local'])
Gio.Settings.sync()
PY
echo 'Probe installed; log in again to load this new test-only extension.'
