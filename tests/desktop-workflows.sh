#!/usr/bin/env bash
# Inside a disposable VM, after login. Restores the original notification setting.
set -euo pipefail
trap 'echo "FAIL at desktop workflow line $LINENO: $BASH_COMMAND" >&2' ERR
TEST_USER=${1:-saffroncore}
TEST_UID=$(id -u "$TEST_USER")
user() { runuser -u "$TEST_USER" -- env DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$TEST_UID/bus" "$@"; }
schema=org.gnome.shell.extensions.saffroncore
notifications=org.gnome.desktop.notifications
original=$(user gsettings get "$notifications" show-banners)
cleanup() {
    user gnome-extensions enable saffroncore@saffroncore.local
    user gsettings set "$schema" focus-until 0
    user gsettings set "$notifications" show-banners "$original"
}
trap cleanup EXIT
toggle() { user gdbus call --session --dest org.gnome.Shell --object-path /org/saffroncore/Shell --method org.saffroncore.Shell.ToggleFocus >/dev/null; sleep 1; }
banner_is() { test "$(user gsettings get "$notifications" show-banners)" = "$1"; }
until_is_zero() { test "$(user gsettings get "$schema" focus-until)" = 'int64 0'; }

user gsettings set "$schema" focus-until 0
user gsettings set "$notifications" show-banners true
toggle
banner_is false
test "$(user gsettings get "$schema" focus-owns-banners)" = true
toggle
banner_is true
until_is_zero
printf 'PASS: Focus pauses and restores enabled banners\n'

user gsettings set "$notifications" show-banners false
toggle
toggle
banner_is false
printf 'PASS: Focus preserves previously disabled banners\n'

user gsettings set "$notifications" show-banners true
toggle
user gsettings set "$schema" focus-until "$(($(date +%s) + 2))"
sleep 4
banner_is true
until_is_zero
printf 'PASS: Timer expiration restores banners\n'

toggle
user gsettings set "$notifications" show-banners true
sleep 1
until_is_zero
banner_is true
printf 'PASS: An explicit notification preference cancels Focus\n'

toggle
user gnome-extensions disable saffroncore@saffroncore.local
sleep 1
banner_is true
until_is_zero
user gnome-extensions enable saffroncore@saffroncore.local
sleep 2
user gnome-extensions info saffroncore@saffroncore.local | grep -q 'State: ACTIVE'
toggle
banner_is false
toggle
banner_is true
printf 'PASS: Extension disable restores preferences; re-enable reconnects controls\n'
