#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Check a complete local build, including the optional GNOME adapter."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile

repo = Path(__file__).resolve().parents[1]
build = Path(sys.argv[1])
version = (repo / 'VERSION').read_text().strip()
packages = set(json.loads((repo / 'packages/components.json').read_text()))
packages.update(p.parent.parent.name for p in (repo / 'packages').glob('*/debian/control'))
special = {
    'saffroncore-lockscreen': {'MIT', 'GPL-3.0-or-later'},
    'saffroncore-wayfire-security': {'MIT', 'GPL-3.0-or-later'},
    'saffroncore-greeter-recovery': {'GPL-2.0-or-later', 'LGPL-2.1-or-later', 'GPL-3.0-or-later'},
}
license_text = (repo / 'LICENSE').read_bytes()
for name in sorted(packages):
    deb, = build.glob(f'{name}_{version}_*.deb')
    data = subprocess.check_output(['dpkg-deb', '--fsys-tarfile', deb])
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        doc = f'./usr/share/doc/{name}/'
        notice = archive.extractfile(doc + 'copyright').read().decode()
        if name in special:
            assert all(term in notice for term in special[name]), name
            assert archive.extractfile(doc + 'LICENSE').read(), name
        else:
            assert 'https://github.com/tommylikestech/SaffronCore' in notice, name
            assert 'Copyright: 2026 SaffronCore contributors' in notice, name
            assert 'License: GPL-3+' in notice and 'any later version' in notice, name
        if name != 'saffroncore-desktop':
            text = 'software-sync-COPYING' if name == 'saffroncore-wayfire-security' else 'LICENSE-SaffronCore'
            assert archive.extractfile(doc + text).read() == license_text, name
        if name == 'saffroncore-native-session':
            assert 'Flathub' in notice and 'applications.md' in notice
        if name == 'saffroncore-recovery-update':
            assert 'payload.json' in notice and 'Embedded Debian packages' in notice
print(f'PASS attribution and license files for {len(packages)} packages')
