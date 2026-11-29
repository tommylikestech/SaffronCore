#!/bin/bash
set -euo pipefail
test "$(sha256sum /home/pilot/.local/share/saffroncore/notes.json | cut -d' ' -f1)" = "$(cat /var/tmp/rename-notes.sha256)"
test ! -d /home/pilot/.local/share/saffron
test -s /home/pilot/.local/state/saffroncore/name-migrated.json
as_user() { runuser -u pilot -- env XDG_RUNTIME_DIR=/run/user/1000 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus "$@"; }
test "$(as_user gsettings get org.gnome.shell.extensions.saffroncore show-desktop-cards)" = false
as_user gnome-extensions info saffroncore@saffroncore.local
as_user gsettings get org.gnome.shell enabled-extensions | grep -F saffroncore@saffroncore.local
if as_user gsettings get org.gnome.shell enabled-extensions | grep -F 'saffron@saffron.local'; then exit 1; fi
test "$(as_user gsettings get org.gnome.desktop.interface icon-theme)" = "'SaffronCore'"
as_user gsettings get org.gnome.desktop.background picture-uri | grep -F /saffroncore/
echo 'PASS: notes/tasks hash, account session, theme, extension identity and saved desktop preference migrated'
