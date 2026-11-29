#!/usr/bin/env bash
# Disposable installed VM only: leaves its desktop locked for manual password login.
set -euo pipefail
TEST_USER=${1:-pilot}
TEST_UID=$(id -u "$TEST_USER")
user() { runuser -u "$TEST_USER" -- env DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$TEST_UID/bus" "$@"; }
schema=org.gnome.shell.extensions.saffroncore
original=$(user gsettings get org.gnome.desktop.notifications show-banners)
trap 'user gsettings set "$schema" focus-until 0; user gsettings set org.gnome.desktop.notifications show-banners "$original"' EXIT
user gsettings set org.gnome.desktop.notifications show-banners true
deadline=$(($(date +%s) + 15))
user gsettings set "$schema" focus-until "$deadline"
sleep 1
loginctl lock-sessions
sleep 3
user gdbus call --session --dest org.gnome.ScreenSaver --object-path /org/gnome/ScreenSaver --method org.gnome.ScreenSaver.GetActive | grep -q true
for method in OpenCompass OpenLibrary ToggleFocus; do
    user gdbus call --session --dest org.gnome.Shell --object-path /org/saffroncore/Shell --method "org.saffroncore.Shell.$method" >/dev/null
done
test "$(user gsettings get "$schema" focus-until)" = "int64 $deadline"
test "$(user gsettings get org.gnome.desktop.notifications show-banners)" = false
printf 'PASS: Lock preserves Focus and rejects Compass/Focus actions\n'
sleep 14
test "$(user gsettings get "$schema" focus-until)" = 'int64 0'
test "$(user gsettings get org.gnome.desktop.notifications show-banners)" = true
printf 'PASS: Focus expires and restores banners while locked\n'
