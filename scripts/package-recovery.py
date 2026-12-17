#!/usr/bin/env python3
"""Build a complete .deb with offline installer, UI and verified desktop payload."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from package_notices import install_notice
import shutil
import subprocess
import tempfile
import urllib.request

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('desktop', type=Path)
parser.add_argument('output', type=Path)
parser.add_argument('--version', help='Override the Debian package version for a test release')
parser.add_argument('--include-native', action='store_true', help='Include the native desktop profile and its architecture-specific packages')
parser.add_argument('--deb-cache', type=Path, help='Optional local mirror of the pinned Debian packages')
args = parser.parse_args()
source = Path(__file__).resolve().parent.parent
def field(name):
    return subprocess.check_output(['dpkg-deb', '-f', str(args.desktop), name], text=True).strip()
if field('Package') != 'saffroncore-desktop' or not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+(?:~(?:alpha|beta)[1-9][0-9]*)?', field('Version')) or field('Architecture') != 'all':
    parser.error('Expected a SaffronCore desktop MAJOR.MINOR.PATCH all-architecture package')
with tempfile.TemporaryDirectory(prefix='saffroncore-recovery-build-') as temp:
    root = Path(temp)
    package = source / 'packages/saffroncore-recovery-update'
    shutil.copytree(package / 'root', root, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(package / 'debian', root / 'DEBIAN')
    if args.version:
        if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9]+)?', args.version):
            parser.error('Expected MAJOR.MINOR.PATCH')
        control = root / 'DEBIAN/control'
        control.write_text(re.sub(r'^Version: .*$', 'Version: ' + args.version, control.read_text(), flags=re.M))
    data = root / 'usr/share/saffroncore-recovery-update'
    # Keep the updater usable before the new desktop components are installed.
    ui_source = source / 'packages/saffroncore-desktop/root/usr/share/saffroncore'
    shutil.copyfile(ui_source/'interface.py', data/'saffron_ui.py')
    shutil.copyfile(ui_source/'interface.css', data/'interface.css')
    (data/'artwork').mkdir(exist_ok=True)
    for icon in ('saffroncore-release-update', 'saffroncore-package-updates'):
        shutil.copyfile(ui_source.parent/'icons/hicolor/scalable/apps'/(icon+'.svg'), data/'artwork'/(icon+'.svg'))
    shutil.copyfile(args.desktop, data / 'saffroncore-desktop.deb')
    components=[]
    identities = {name:'all' for name in json.loads((source/'packages/components.json').read_text())}
    if args.include_native:
        identities.update({'saffroncore-native-session':'all', 'saffroncore-wayfire-security':'amd64',
            'saffroncore-lockscreen':'amd64', 'saffroncore-greeter-theme':'all',
            'saffroncore-greeter-recovery':'amd64', 'saffroncore-native-desktop':'all'})
    for name, architecture in identities.items():
        component=args.desktop.parent/f'{name}_{field("Version")}_{architecture}.deb'
        for key, expected in [('Package',name),('Version',field('Version')),('Architecture',architecture)]:
            if subprocess.check_output(['dpkg-deb','-f',str(component),key],text=True).strip()!=expected:
                parser.error('Component package identity mismatch: '+name)
        filename=name+'.deb'
        shutil.copyfile(component,data/filename)
        components.append({'name':name,'version':field('Version'),'architecture':architecture,'filename':filename,
                           'sha256':hashlib.sha256(component.read_bytes()).hexdigest()})
    migration = []
    if args.include_native:
        pins = source / 'packages/native-migration-dependencies.json'
        migration = json.loads(pins.read_text())
        shutil.copyfile(pins, data / pins.name)
    dependencies = json.loads((source/'packages/release-dependencies.json').read_text())
    (data / 'payload.json').write_text(json.dumps({'name': field('Package'), 'version': field('Version'),
        'architecture': field('Architecture'), 'sha256': hashlib.sha256(args.desktop.read_bytes()).hexdigest(),
        'components':components, 'dependencies': dependencies, 'migration': migration}, indent=2) + '\n')
    for dependency in dependencies + migration:
        local = args.deb_cache.glob(dependency['name']+'_*.deb') if args.deb_cache else ()
        payload = next((f.read_bytes() for f in local if hashlib.sha256(f.read_bytes()).hexdigest() == dependency['sha256']), None)
        if payload is None:
            with urllib.request.urlopen(dependency['url'], timeout=60) as response:
                payload=response.read(32*1024*1024+1)
        if len(payload)>32*1024*1024 or hashlib.sha256(payload).hexdigest()!=dependency['sha256']:
            parser.error('Pinned upstream dependency hash mismatch: '+dependency['name'])
        target=data/dependency['filename'];target.write_bytes(payload)
        for key in ('Package','Version','Architecture'):
            if subprocess.check_output(['dpkg-deb','-f',str(target),key],text=True).strip()!=dependency[{'Package':'name','Version':'version','Architecture':'architecture'}[key]]:
                parser.error('Pinned upstream dependency identity mismatch')
    docs = root / 'usr/share/doc/saffroncore-recovery-update'
    docs.mkdir(parents=True)
    for name in ('START-HERE.txt', 'LOGIN-RECOVERY.txt'):
        shutil.copyfile(source / 'docs/recovery' / name, docs / name)
    built_version = re.search(r'^Version: (.+)$', (root / 'DEBIAN/control').read_text(), flags=re.M).group(1)
    if not args.version and built_version != field('Version'):
        parser.error('Desktop and updater versions must match')
    guide = docs / 'START-HERE.txt'
    guide.write_text(re.sub(r'saffroncore-recovery-update_[0-9A-Za-z.+:~\-]+_all\.deb',
        f'saffroncore-recovery-update_{built_version}_all.deb', guide.read_text()))
    install_notice(docs)
    shutil.copyfile(source / 'RISK-NOTICE.txt', docs / 'RISK-NOTICE.txt')
    wants = root / 'usr/lib/systemd/system/system-update.target.wants'
    wants.mkdir()
    (wants / 'saffroncore-offline-update.service').symlink_to('../saffroncore-offline-update.service')
    for path in root.rglob('*'):
        if path.is_symlink():
            continue
        path.chmod(0o755 if path.is_dir() else 0o644)
    for name in ('DEBIAN/postinst', 'DEBIAN/prerm', 'usr/bin/saffroncore-system-update',
                 'usr/bin/saffroncore-package-installer', 'usr/libexec/saffroncore-package-install',
                 'usr/sbin/saffroncore-account-repair', 'usr/libexec/saffroncore-offline-update', 'usr/libexec/saffroncore-online-install'):
        (root / name).chmod(0o755)
    (root / 'DEBIAN/conffiles').write_text('/etc/xdg/autostart/org.saffroncore.UpdateResult.desktop\n')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['dpkg-deb', '--root-owner-group', '--build', str(root), str(args.output)], check=True)
if args.output.stat().st_size > 32 * 1024 * 1024:
    parser.error('The signed update exceeds the installed client size limit')
args.output.with_name(args.output.name + '.sha256').write_text(
    f'{hashlib.sha256(args.output.read_bytes()).hexdigest()}  {args.output.name}\n')
print(f'Built complete recovery package: {args.output} ({args.output.stat().st_size:,} bytes)')
