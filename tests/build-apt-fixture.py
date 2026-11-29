#!/usr/bin/env python3
"""Build a signed disposable APT repository to prove upgrades, dependencies and holds."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

output = Path(sys.argv[1]); output.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as temp:
    stage = Path(temp)
    for name, versions in [('saffroncore-qa-upgrade', [1, 2]), ('saffroncore-qa-held', [1, 2]), ('saffroncore-qa-dependency', [1])]:
        for version in versions:
            package = stage / (name + str(version))
            (package / 'DEBIAN').mkdir(parents=True)
            extra = 'Depends: saffroncore-qa-dependency\n' if name == 'saffroncore-qa-upgrade' and version == 2 else ''
            (package / 'DEBIAN/control').write_text(f'Package: {name}\nVersion: {version}\nArchitecture: all\nMaintainer: SaffronCore QA <qa@example.invalid>\n{extra}Description: Disposable VM update fixture\n')
            subprocess.run(['dpkg-deb', '--root-owner-group', '--build', str(package), str(output / (name + '_' + str(version) + '.deb'))], check=True)
    packages = subprocess.check_output(['dpkg-scanpackages', '.', '/dev/null'], cwd=output)
    (output / 'Packages').write_bytes(packages)
    (output / 'Release').write_text('Origin: SaffronCore QA\nLabel: Disposable VM only\nSuite: qa\nCodename: qa\nArchitectures: all amd64\nDate: ' + time.strftime('%a, %d %b %Y %H:%M:%S +0000', time.gmtime()) + '\nSHA256:\n ' + hashlib.sha256(packages).hexdigest() + ' ' + str(len(packages)) + ' Packages\n')
    keyring = stage / 'gnupg'; keyring.mkdir(mode=0o700)
    gpg = ['gpg', '--homedir', str(keyring), '--batch', '--pinentry-mode', 'loopback', '--passphrase', '']
    subprocess.run(gpg + ['--quick-generate-key', 'SaffronCore disposable VM QA', 'ed25519', 'sign', '1d'], check=True)
    with (output / 'qa-key.gpg').open('wb') as public:
        subprocess.run(gpg + ['--export'], stdout=public, check=True)
    subprocess.run(gpg + ['--output', str(output / 'InRelease'), '--clearsign', str(output / 'Release')], check=True)
print('Signed disposable APT fixture:', output)
