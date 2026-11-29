#!/bin/bash
# Disposable live VM: validate the actual mounted ISO and the bundled updater.
set -euo pipefail
test "$(dpkg-query -W -f='${Version}' saffron-desktop)" = 1.2.7
test "$(dpkg-query -W -f='${Version}' saffron-recovery-update)" = 1.2.7-1
grep -qx 'PRETTY_NAME="Saffron Version 1"' /etc/os-release
python3 - <<'PY'
import hashlib, json
from pathlib import Path
folder = Path('/usr/share/saffron-recovery-update')
assert json.loads((folder/'updates.json').read_text()) == {'catalog_url': 'https://raw.githubusercontent.com/tommylikestech/saffron/main/updates/releases.txt'}
payload = json.loads((folder/'payload.json').read_text())
assert payload['version'] == '1.2.7'
assert hashlib.sha256((folder/'saffron-desktop.deb').read_bytes()).hexdigest() == payload['sha256']
assert (folder/'package_updates.py').is_file()
assert 'Version 1' in Path('/usr/share/saffron/welcome.py').read_text()
print('PASS: Version 1 identity, complete desktop payload, new updater and private raw-file host setting')
PY
cd /run/live/medium
sha256sum -c sha256sum.txt >/tmp/saffron-iso-checksums.log
echo 'PASS: every embedded ISO checksum'
