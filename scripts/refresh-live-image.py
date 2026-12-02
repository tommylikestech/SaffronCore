#!/usr/bin/env python3
"""Refresh a trusted SaffronCore ISO's packages while preserving its hybrid boot layout.

Use full scripts/build.sh when changing the Debian base, kernel or package list.
This maintenance path requires root and an empty Linux-filesystem work directory.
"""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import re

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('iso', type=Path)
parser.add_argument('desktop', type=Path)
parser.add_argument('updater', type=Path)
parser.add_argument('output', type=Path)
parser.add_argument('--workdir', type=Path, required=True)
parser.add_argument('--reuse-work-tree', action='store_true', help='Repackage a trusted retained tree from this same source ISO')
args = parser.parse_args()
if os.geteuid() != 0:
    parser.error('Root is required for squashfs extraction and chroot package installation')
source = Path(__file__).resolve().parents[1]
version=(source/'VERSION').read_text().strip()
channel=(source/'CHANNEL').read_text().strip()
if channel not in ('stable', 'testing'):
    parser.error('CHANNEL must be stable or testing')
work = args.workdir.resolve()
if str(work).startswith('/mnt/') or (work.exists() and any(work.iterdir()) and not args.reuse_work_tree):
    parser.error('Use an empty directory on a Linux filesystem')
if args.output.exists():
    parser.error('Output already exists; choose a new output file')
for package, expected in [(args.desktop, 'saffroncore-desktop'), (args.updater, 'saffroncore-recovery-update')]:
    name = subprocess.check_output(['dpkg-deb', '-f', str(package), 'Package'], text=True).strip()
    if subprocess.check_output(['dpkg-deb', '-f', str(package), 'Version'], text=True).strip()!=version:
        parser.error('Both packages must match VERSION')
    if name != expected:
        parser.error('Unexpected input package: ' + name)
work.mkdir(parents=True, exist_ok=True)
if shutil.disk_usage(work).free < 12 * 1024**3:
    parser.error('At least 12 GiB of free work space is required')
binary, root = work / 'binary', work / 'root'
with args.iso.open('rb') as incoming:
    source_hash = hashlib.file_digest(incoming, 'sha256').hexdigest()
provenance = work / 'source-iso.sha256'
if args.reuse_work_tree:
    if not provenance.is_file() or provenance.read_text().strip() != source_hash or not (root / 'etc/os-release').is_file():
        parser.error('The retained work tree does not match this source ISO')
else:
    subprocess.run(['xorriso', '-osirrox', 'on', '-indev', str(args.iso.resolve()), '-extract', '/', str(binary)], check=True)
    provenance.write_text(source_hash + '\n')
squash = binary / 'live/filesystem.squashfs'
if not args.reuse_work_tree:
    subprocess.run(['unsquashfs', '-no-progress', '-d', str(root), str(squash)], check=True)
if not any(line in ('ID=saffroncore', 'ID=saffron') for line in (root / 'etc/os-release').read_text().splitlines()):
    parser.error('The input image is not a current or legacy SaffronCore image')
for package, filename in [(args.desktop, 'saffroncore-desktop.deb'), (args.updater, 'saffroncore-updater.deb')]:
    shutil.copyfile(package, root / 'tmp' / filename)
components=[]
dependency_root = work/'updater-dependencies'
subprocess.run(['dpkg-deb','-x',str(args.updater.resolve()),str(dependency_root)],check=True)
dependency_data = dependency_root/'usr/share/saffroncore-recovery-update'
dependency_meta = __import__('json').loads((dependency_data/'payload.json').read_text())
for part in dependency_meta.get('dependencies', []):
    package = dependency_data/part['filename']
    if hashlib.sha256(package.read_bytes()).hexdigest() != part['sha256']:
        parser.error('Damaged offline dependency: '+part['name'])
    shutil.copyfile(package,root/'tmp'/package.name)
    components.append('/tmp/'+package.name)
for name in __import__('json').loads((source/'packages/components.json').read_text()):
    component=args.desktop.parent/f'{name}_{version}_all.deb'
    for field, expected in [('Package',name),('Version',version),('Architecture','all')]:
        if subprocess.check_output(['dpkg-deb','-f',str(component),field],text=True).strip()!=expected:
            parser.error('Component identity mismatch: '+name)
    shutil.copyfile(component,root/'tmp'/component.name)
    components.append('/tmp/'+component.name)
subprocess.run(['chroot', str(root), 'dpkg', '--force-confnew', '--install', '/tmp/saffroncore-desktop.deb', *components, '/tmp/saffroncore-updater.deb'], check=True,
               env=dict(os.environ, DEBIAN_FRONTEND='noninteractive'))
for legacy in ('saffron-desktop', 'saffron-recovery-update'):
    status = subprocess.run(['chroot', str(root), 'dpkg-query', '-W', '-f=${db:Status-Status}', legacy], text=True, capture_output=True)
    if status.stdout == 'config-files':
        subprocess.run(['chroot', str(root), 'dpkg', '--purge', legacy], check=True)
# Reapply build-owned configuration from current source on the disposable image.
shutil.copytree(source / 'config/includes.chroot', root, dirs_exist_ok=True)
hook = root / 'tmp/saffroncore-branding-hook'
shutil.copyfile(source / 'config/hooks/live/0500-saffroncore.hook.chroot', hook)
validator = root / 'usr/lib/saffroncore-build/validate-settings.py'
validator.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(source / 'tests/validate-settings.py', validator)
subprocess.run(['chroot', str(root), 'sh', '/tmp/saffroncore-branding-hook'], check=True)
hook.unlink()
for filename in ('etc/hostname', 'etc/hosts'):
    p = root / filename
    if p.exists():
        p.write_text(re.sub(r'\bsaffron\b', 'saffroncore', p.read_text()))
for obsolete in (root / 'etc/systemd/system/thermald.service.d/saffron.conf', root / 'etc/dconf/db/saffron'):
    if obsolete.is_file():
        obsolete.unlink()
subprocess.run(['chroot', str(root), 'dconf', 'update'], check=True)
for filename in ['saffroncore-desktop.deb', 'saffroncore-updater.deb']:
    (root / 'tmp' / filename).unlink()
for path in components:
    (root/path.lstrip('/')).unlink()
manifest = subprocess.check_output(['chroot', str(root), 'dpkg-query', '-W', '-f=${Package}\t${Version}\n'])
(root / 'usr/share/saffroncore/package-manifest.tsv').write_bytes(manifest)
args.output.parent.mkdir(parents=True, exist_ok=True)
(args.output.parent / 'package-manifest.tsv').write_bytes(manifest)
subprocess.run(['mksquashfs', str(root), str(work / 'filesystem.squashfs'), '-noappend', '-comp', 'xz', '-processors', '8', '-no-progress'], check=True)
os.replace(work / 'filesystem.squashfs', squash)
(binary / 'live/filesystem.packages').write_bytes(manifest)
changed = [squash, binary / 'live/filesystem.packages']
removed = []
# This identifies the refreshed media, not the original Debian snapshot.
media_info = binary / '.disk/info'
if media_info.is_file():
    media_info.write_text(f'SaffronCore {version} ({channel.title()}) - Debian trixie amd64 live\n')
legacy_notice = binary / 'SAFFRON.txt'
if legacy_notice.exists():
    legacy_notice.rename(binary / 'SAFFRONCORE.txt')
    (work / 'remove-legacy-notice').touch()
if (work / 'remove-legacy-notice').exists():
    removed.append('/SAFFRON.txt')
# The live kernel must use the newly branded initramfs as well as the squashfs.
for path in (binary / 'live').glob('initrd*'):
    if path.is_file():
        candidates = sorted((root / 'boot').glob('initrd.img-*'))
        if len(candidates) != 1:
            raise RuntimeError('Expected one live kernel/initramfs pair')
        shutil.copyfile(candidates[0], path)
        changed.append(path)
for path in binary.rglob('*'):
    if path.is_file() and (path.suffix in ('.cfg', '.txt') or path.name == 'info') and path.stat().st_size < 2**20:
        try:
            text = path.read_text()
        except UnicodeError:
            continue
        revised = re.sub(r'Saffron(?!Core)', 'SaffronCore', text)
        revised = re.sub(r'saffron(?!core)', 'saffroncore', revised)
        revised = re.sub(r'SAFFRON(?!CORE)', 'SAFFRONCORE', revised)
        revised = re.sub(r'SaffronCore (?:Version (?:One|1)(?: First Release)?|[0-9]+\.[0-9]+\.[0-9]+)', 'SaffronCore '+version, revised, flags=re.I)
        if revised != text:
            path.write_text(revised)
        changed.append(path)
for name, width, height in [('isolinux/splash.png', 640, 480), ('boot/grub/splash.png', 800, 600)]:
    path = binary / name
    subprocess.run(['rsvg-convert', '-w', str(width), '-h', str(height), '-o', str(path), str(source / 'config/bootloaders/splash.svg')], check=True)
    changed.append(path)
excluded = {'isolinux/isolinux.bin', 'isolinux/boot.cat', 'boot/boot.bin', 'boot/grub/stage2_eltorito'}
rows = []
for path in sorted(binary.rglob('*')):
    relative = path.relative_to(binary).as_posix()
    if not path.is_file() or relative in excluded or path.name.endswith(('SUMS', 'sum.txt', 'sum.README')):
        continue
    with path.open('rb') as stream:
        rows.append(hashlib.file_digest(stream, 'sha256').hexdigest() + '  ./' + relative)
(binary / 'sha256sum.txt').write_text('\n'.join(rows) + '\n')
changed.append(binary / 'sha256sum.txt')
command = ['xorriso', '-indev', str(args.iso.resolve()), '-outdev', str(args.output.resolve())]
if removed:
    command += ['-rm', *removed, '--']
for path in changed:
    command += ['-map', str(path), '/' + path.relative_to(binary).as_posix()]
command += ['-application_id', 'SaffronCore '+version, '-publisher', 'SaffronCore Project', '-volid', 'SAFFRONCORE_'+version, '-boot_image', 'any', 'replay', '-commit', '-end']
subprocess.run(command, check=True)
print('Refreshed ISO:', args.output)
print('Work tree retained for inspection:', work)
