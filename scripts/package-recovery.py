#!/usr/bin/env python3
"""Build a complete .deb with offline installer, UI and verified desktop payload."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('desktop', type=Path)
parser.add_argument('output', type=Path)
parser.add_argument('--version', help='Override the Debian package version for a test release')
args = parser.parse_args()
source = Path(__file__).resolve().parent.parent
def field(name):
    return subprocess.check_output(['dpkg-deb', '-f', str(args.desktop), name], text=True).strip()
if field('Package') != 'saffron-desktop' or not field('Version').startswith('1.2.') or field('Architecture') != 'all':
    parser.error('Expected the Saffron desktop Version One all-architecture package')
with tempfile.TemporaryDirectory(prefix='saffron-recovery-build-') as temp:
    root = Path(temp)
    package = source / 'packages/saffron-recovery-update'
    shutil.copytree(package / 'root', root, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(package / 'debian', root / 'DEBIAN')
    if args.version:
        import re
        if not re.fullmatch(r'1\.2\.[0-9]+-[0-9]+', args.version):
            parser.error('Expected 1.2.PATCH-REVISION')
        control = root / 'DEBIAN/control'
        control.write_text(re.sub(r'^Version: .*$', 'Version: ' + args.version, control.read_text(), flags=re.M))
    data = root / 'usr/share/saffron-recovery-update'
    shutil.copyfile(args.desktop, data / 'saffron-desktop.deb')
    (data / 'payload.json').write_text(json.dumps({'name': field('Package'), 'version': field('Version'),
        'architecture': field('Architecture'), 'sha256': hashlib.sha256(args.desktop.read_bytes()).hexdigest()}, indent=2) + '\n')
    docs = root / 'usr/share/doc/saffron-recovery-update'
    docs.mkdir(parents=True)
    for name in ('START-HERE.txt', 'LOGIN-RECOVERY.txt'):
        shutil.copyfile(source / 'docs/recovery' / name, docs / name)
    shutil.copyfile(source / 'LICENSE', docs / 'copyright')
    shutil.copyfile(source / 'RISK-NOTICE.txt', docs / 'RISK-NOTICE.txt')
    wants = root / 'usr/lib/systemd/system/system-update.target.wants'
    wants.mkdir()
    (wants / 'saffron-offline-update.service').symlink_to('../saffron-offline-update.service')
    for path in root.rglob('*'):
        if path.is_symlink():
            continue
        path.chmod(0o755 if path.is_dir() else 0o644)
    for name in ('DEBIAN/postinst', 'DEBIAN/prerm', 'usr/bin/saffron-system-update',
                 'usr/sbin/saffron-account-repair', 'usr/libexec/saffron-offline-update', 'usr/libexec/saffron-online-install'):
        (root / name).chmod(0o755)
    (root / 'DEBIAN/conffiles').write_text('/etc/xdg/autostart/org.saffron.UpdateResult.desktop\n')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['dpkg-deb', '--root-owner-group', '--build', str(root), str(args.output)], check=True)
args.output.with_name(args.output.name + '.sha256').write_text(
    f'{hashlib.sha256(args.output.read_bytes()).hexdigest()}  {args.output.name}\n')
print(f'Built complete recovery package: {args.output} ({args.output.stat().st_size:,} bytes)')
