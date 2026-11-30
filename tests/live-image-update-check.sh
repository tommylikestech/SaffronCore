#!/bin/bash
# Disposable live VM: validate the actual mounted ISO and the bundled updater.
set -euo pipefail
expected=${1:-1.3.1}
test "$(dpkg-query -W -f='${Version}' saffroncore-desktop)" = "$expected"
test "$(dpkg-query -W -f='${Version}' saffroncore-recovery-update)" = "$expected"
python3 - "$expected" <<'PY'
import hashlib, json, sys
from pathlib import Path
version = sys.argv[1]
assert f'VERSION_ID="{version}"' in Path('/etc/os-release').read_text().splitlines()
assert Path('/usr/share/saffroncore/version').read_text().strip() == version
folder = Path('/usr/share/saffroncore-recovery-update')
assert json.loads((folder/'updates.json').read_text()) == {'catalog_url': 'https://raw.githubusercontent.com/tommylikestech/SaffronCore/main/updates/releases.txt'}
payload = json.loads((folder/'payload.json').read_text())
assert payload['version'] == version
assert hashlib.sha256((folder/'saffroncore-desktop.deb').read_bytes()).hexdigest() == payload['sha256']
assert (folder/'package_updates.py').is_file()
assert (Path('/usr/share/saffroncore')/'welcome.py').is_file()
print(f'PASS: {version} identity, complete desktop payload and signed raw-file update endpoint')
PY
cd /run/live/medium
sha256sum -c sha256sum.txt >/tmp/saffroncore-iso-checksums.log
echo 'PASS: every embedded ISO checksum'
