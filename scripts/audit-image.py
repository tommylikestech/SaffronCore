#!/usr/bin/env python3
"""Audit an extracted, trusted release image before publication (Linux/root)."""
import argparse
import json
from pathlib import Path
import re
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('root', type=Path)
parser.add_argument('source_mapping', type=Path)
parser.add_argument('output', type=Path)
args = parser.parse_args()
root = args.root.resolve()
assert root != Path('/') and (root/'etc/os-release').is_file()
assert 'ID=saffroncore' in (root/'etc/os-release').read_text().splitlines()
# Check the finished filesystem, after build hooks have run. Branding must not
# replace an installed system's unique loader ID during later shim updates.
grub_default = 'etc/default/grub.d/saffroncore.cfg'
source = Path(__file__).resolve().parents[1]
assert (root/grub_default).read_bytes() == (source/'packages/saffroncore-desktop/root'/grub_default).read_bytes(), 'Image GRUB defaults differ from the audited package'
probe = subprocess.check_output(['chroot', str(root), '/bin/sh', '-c',
    'GRUB_DISTRIBUTOR=SaffronCore-test-install; . /etc/default/grub.d/saffroncore.cfg; printf "%s" "$GRUB_DISTRIBUTOR"'], text=True)
assert probe == 'SaffronCore-test-install', 'Branding overwrites the installation-specific EFI loader ID'
rows = subprocess.check_output(['chroot', str(root), 'dpkg-query', '-W',
    '-f=${Package}\t${Version}\t${db:Status-Status}\n'], text=True)
packages = {name: version for name, version, status in
            (line.split('\t') for line in rows.splitlines()) if status == 'installed'}
for name in ('grub-efi-amd64-signed', 'shim-signed', 'mokutil', 'grub-pc-bin',
             'intel-microcode', 'amd64-microcode', 'saffroncore-desktop', 'saffroncore-recovery-update'):
    assert name in packages, ('Required image package missing; audit the extracted squashfs, not live-build cleanup state', name)
known = {r['binary'].split(':')[0]: r['version'] for r in json.loads(args.source_mapping.read_text())}
owned = {'saffroncore-desktop', 'saffroncore-recovery-update', *json.loads((source/'packages/components.json').read_text())}
for name in owned:
    assert packages.get(name) == (source/'VERSION').read_text().strip(), ('Component missing or version mismatch', name)
uncovered = {k: v for k, v in packages.items()
             if k not in owned and known.get(k) != v}
assert not uncovered, ('Missing corresponding-source versions', uncovered)
for name in ('firmware-b43-installer', 'firmware-b43legacy-installer', 'firmware-ipw2x00', 'firmware-ivtv'):
    assert name not in packages, name
for directory in ('usr/lib/firmware/b43', 'usr/lib/firmware/b43legacy'):
    assert not any(p.is_file() for p in (root/directory).rglob('*')), directory
assert not list((root/'home').iterdir())
for name in ('etc/machine-id', 'var/lib/dbus/machine-id'):
    p = root/name
    assert not p.exists() or not p.read_bytes(), name
assert all(line.split(':')[1] in ('!', '*', '!*', '!!')
           for line in (root/'etc/shadow').read_text().splitlines())
assert not list((root/'etc/NetworkManager/system-connections').glob('*'))
assert not list((root/'etc/ssh').glob('ssh_host_*_key'))
patterns = re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}')
count = 0
findings = []
for folder in ('etc', 'root', 'home', 'var/log', 'var/lib/NetworkManager', 'var/lib/AccountsService', 'var/lib/systemd'):
    for p in (root/folder).rglob('*'):
        if not p.is_file() or p.is_symlink():
            continue
        count += 1
        data = p.read_bytes()
        if patterns.search(data) or (p.name in ('.bash_history', '.python_history', 'random-seed') and data):
            findings.append(str(p.relative_to(root)))
assert not findings, findings
assert not subprocess.check_output(['chroot', str(root), 'dpkg', '--audit'], text=True)
microcode = subprocess.check_output(['lsinitramfs', str(next((root/'boot').glob('initrd.img-*')))], text=True)
for vendor in ('GenuineIntel', 'AuthenticAMD'):
    assert f'kernel/x86/microcode/{vendor}.bin' in microcode
for name in ('fonts-inter', 'papirus-icon-theme', 'adwaita-icon-theme'):
    assert (root/'usr/share/doc'/name/'copyright').is_file(), name
report = {
    'packages': len(packages), 'saffroncore_version': packages['saffroncore-desktop'],
    'upstream_source_coverage': 'Every included upstream binary version is covered by the supplied source mapping',
    'removed_since_source_mapping': {k: v for k, v in known.items() if k not in packages},
    'configuration_files_scanned': count, 'credential_pattern_findings': findings,
    'home': 'empty', 'machine_ids': 'empty', 'preconfigured_passwords': 'locked',
    'network_credentials': 'absent', 'ssh_host_private_keys': 'absent',
    'dpkg_audit': 'clean', 'early_microcode': ['Intel', 'AMD'],
    'excluded_firmware': 'b43/b43legacy extracted blobs and four excluded installer/license-dialog packages absent',
    'font_and_icon_copyright_notices': 'present',
    'grub_branding': 'Matches package defaults and preserves installation-specific loader IDs',
    'scope': 'Release-content checks; not a comprehensive vulnerability or legal clearance assessment',
}
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
