#!/bin/bash
# Disposable Saffron 1.0 VM ONLY. Prepares a deliberate configuration edit.
set -euo pipefail
test "$(dpkg-query -W -f='${Version}' saffron-desktop)" = 1.0.0
printf '\n# updater preservation test\n' >> /etc/xdg/autostart/org.saffron.Welcome.desktop
runuser -u pilot -- env DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
    gsettings set org.gnome.desktop.interface clock-show-seconds true
python3 - <<'PY'
from pathlib import Path
text = Path('/tmp/saffron-update-1.1.run').read_text()
start = text.index("<<'SAFFRON_DEB_BASE64'\n") + len("<<'SAFFRON_DEB_BASE64'\n")
text = text[:start] + ('A' if text[start] != 'A' else 'B') + text[start + 1:]
Path('/tmp/saffron-update-corrupt.run').write_text(text)
PY
if runuser -u pilot -- bash /tmp/saffron-update-corrupt.run --check > /tmp/corrupt-check.log 2>&1; then
    echo 'FAIL: corrupt package was accepted' >&2
    exit 1
fi
grep -q 'checksum does not match' /tmp/corrupt-check.log
test "$(dpkg-query -W -f='${Version}' saffron-desktop)" = 1.0.0
test ! -d /var/backups/saffron
printf 'PASS: damaged payload rejected without package or backup changes\n'
runuser -u pilot -- bash /tmp/saffron-update-1.1.run --check
test "$(dpkg-query -W -f='${Version}' saffron-desktop)" = 1.0.0
printf 'PASS: non-root preflight leaves 1.0 installed\n'
