#!/bin/bash
# Disposable logged-in guest only. Restore the favorite list after testing.
set -euo pipefail
test_user=${1:-pilot}
test_uid=$(id -u "$test_user")
runuser -u "$test_user" -- env DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$test_uid/bus" python3 - <<'PY'
from gi.repository import Gio
import subprocess,ast
s=Gio.Settings.new('org.gnome.shell');original=s.get_strv('favorite-apps')
assert 'org.saffroncore.Welcome.desktop' in original
without=[app for app in original if app!='org.saffroncore.Welcome.desktop']
try:
 s.set_strv('favorite-apps',without);Gio.Settings.sync()
 subprocess.run(['python3','/usr/share/saffroncore/session.py'],check=True)
 actual=ast.literal_eval(subprocess.check_output(['gsettings','get','org.gnome.shell','favorite-apps'],text=True))
 assert actual==without,actual
 print('PASS: Home pinned on migration; an explicit unpin stays unpinned on the next session')
finally:
 s.set_strv('favorite-apps',original);Gio.Settings.sync()
PY
