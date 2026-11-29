#!/usr/bin/env python3
"""Refresh a trusted Saffron ISO's packages while preserving its hybrid boot layout.

Use full scripts/build.sh when changing the Debian base, kernel or package list.
This maintenance path requires root and an empty Linux-filesystem work directory.
"""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('iso', type=Path)
parser.add_argument('desktop', type=Path)
parser.add_argument('updater', type=Path)
parser.add_argument('output', type=Path)
parser.add_argument('--workdir', type=Path, required=True)
args = parser.parse_args()
if os.geteuid() != 0:
    parser.error('Root is required for squashfs extraction and chroot package installation')
source = Path(__file__).resolve().parents[1]
work = args.workdir.resolve()
if str(work).startswith('/mnt/') or (work.exists() and any(work.iterdir())):
    parser.error('Use an empty directory on a Linux filesystem')
if args.output.exists():
    parser.error('Output already exists; choose a new output file')
for package, expected in [(args.desktop, 'saffron-desktop'), (args.updater, 'saffron-recovery-update')]:
    name = subprocess.check_output(['dpkg-deb', '-f', str(package), 'Package'], text=True).strip()
    if name != expected:
        parser.error('Unexpected input package: ' + name)
work.mkdir(parents=True, exist_ok=True)
if shutil.disk_usage(work).free < 12 * 1024**3:
    parser.error('At least 12 GiB of free work space is required')
binary, root = work / 'binary', work / 'root'
subprocess.run(['xorriso', '-osirrox', 'on', '-indev', str(args.iso.resolve()), '-extract', '/', str(binary)], check=True)
squash = binary / 'live/filesystem.squashfs'
subprocess.run(['unsquashfs', '-no-progress', '-d', str(root), str(squash)], check=True)
if 'ID=saffron' not in (root / 'etc/os-release').read_text():
    parser.error('The input image is not Saffron')
for package, filename in [(args.desktop, 'saffron-desktop.deb'), (args.updater, 'saffron-updater.deb')]:
    shutil.copyfile(package, root / 'tmp' / filename)
subprocess.run(['chroot', str(root), 'dpkg', '--force-confnew', '--install', '/tmp/saffron-desktop.deb', '/tmp/saffron-updater.deb'], check=True,
               env=dict(os.environ, DEBIAN_FRONTEND='noninteractive'))
for filename in ['saffron-desktop.deb', 'saffron-updater.deb']:
    (root / 'tmp' / filename).unlink()
for path in [root / 'etc/issue', root / 'etc/issue.net']:
    path.write_text(path.read_text().replace('Version One', 'Version 1'))
manifest = subprocess.check_output(['chroot', str(root), 'dpkg-query', '-W', '-f=${Package}\t${Version}\n'])
(root / 'usr/share/saffron/package-manifest.tsv').write_bytes(manifest)
args.output.parent.mkdir(parents=True, exist_ok=True)
(args.output.parent / 'package-manifest.tsv').write_bytes(manifest)
subprocess.run(['mksquashfs', str(root), str(work / 'filesystem.squashfs'), '-noappend', '-comp', 'xz', '-processors', '8', '-no-progress'], check=True)
os.replace(work / 'filesystem.squashfs', squash)
(binary / 'live/filesystem.packages').write_bytes(manifest)
changed = [squash, binary / 'live/filesystem.packages']
for path in binary.rglob('*'):
    if path.is_file() and (path.suffix in ('.cfg', '.txt') or path.name == 'info') and path.stat().st_size < 2**20:
        try:
            text = path.read_text()
        except UnicodeError:
            continue
        revised = text.replace('Version One', 'Version 1').replace('VERSION ONE', 'VERSION 1')
        if revised != text:
            path.write_text(revised); changed.append(path)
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
for path in changed:
    command += ['-map', str(path), '/' + path.relative_to(binary).as_posix()]
command += ['-boot_image', 'any', 'replay', '-commit', '-end']
subprocess.run(command, check=True)
print('Refreshed ISO:', args.output)
print('Work tree retained for inspection:', work)
