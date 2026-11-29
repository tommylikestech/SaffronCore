#!/bin/bash
# Disposable live VM: validate the actual mounted ISO and the bundled updater.
set -euo pipefail
test "$(dpkg-query -W -f='${Version}' saffroncore-desktop)" = 1.2.10
test "$(dpkg-query -W -f='${Version}' saffroncore-recovery-update)" = 1.2.10-1
grep -qx 'PRETTY_NAME="SaffronCore Version 1 First Release"' /etc/os-release
python3 - <<'PY'
import hashlib, json
from pathlib import Path
folder = Path('/usr/share/saffroncore-recovery-update')
assert json.loads((folder/'updates.json').read_text()) == {'catalog_url': 'https://raw.githubusercontent.com/tommylikestech/SaffronCore/main/updates/releases.txt'}
payload = json.loads((folder/'payload.json').read_text())
assert payload['version'] == '1.2.10'
assert hashlib.sha256((folder/'saffroncore-desktop.deb').read_bytes()).hexdigest() == payload['sha256']
assert (folder/'package_updates.py').is_file()
assert 'Version 1' in Path('/usr/share/saffroncore/welcome.py').read_text()
print('PASS: Version 1 identity, complete desktop payload, new updater and private raw-file host setting')
PY
cd /run/live/medium
sha256sum -c sha256sum.txt >/tmp/saffroncore-iso-checksums.log
echo 'PASS: every embedded ISO checksum'
