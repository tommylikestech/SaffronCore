#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Cross-check 2.2.0's signed source indices and notices without installing the OS."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[1]
KEY = ROOT / 'packages/saffroncore-recovery-update/root/usr/share/saffroncore-recovery-update/update-key.pem'
VERSION = '2.2.0'
PREFIX = 'SaffronCore-' + VERSION
SOURCE = PREFIX + '-source.tar.gz'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def compare_desktop(archive, updater):
    """Compare editable runtime files to the outer and embedded Debian packages."""
    expected = {}
    for item in archive:
        if not item.isfile() or not item.name.startswith(PREFIX + '/packages/'):
            continue
        path = item.name.partition('/root/')[2]
        if path.endswith(('.py', '.qml', '.css', '.js', '.sh')):
            require(path not in expected, 'ambiguous source ' + path)
            expected[path] = archive.extractfile(item).read()
    count = len(expected)
    require(count > 0, 'missing desktop sources')

    def compare(package, outer):
        payload = subprocess.check_output(['dpkg-deb', '--fsys-tarfile', '-'], input=package)
        components = 0
        with tarfile.open(fileobj=io.BytesIO(payload)) as files:
            for member in files:
                if not member.isfile():
                    continue
                name = member.name.removeprefix('./')
                if name in expected:
                    require(files.extractfile(member).read() == expected.pop(name),
                            'runtime does not match source ' + name)
                if (outer and name.startswith('usr/share/saffroncore-recovery-update/saffroncore-')
                        and name.endswith('.deb')):
                    compare(files.extractfile(member).read(), False)
                    components += 1
        return components

    components = compare(updater.read_bytes(), True)
    require(components == 12, 'unexpected number of embedded SaffronCore packages')
    require(not expected, 'unmatched runtime files ' + ', '.join(expected))
    print(f'{count} script and UI paths matched the signed recovery package')


def audit(folder):
    manifest = folder / 'SHA256SUMS'
    subprocess.run(['openssl', 'pkeyutl', '-verify', '-pubin', '-inkey', KEY,
                    '-rawin', '-in', manifest, '-sigfile', folder / 'SHA256SUMS.sig'],
                   check=True)
    digests = {}
    for line in manifest.read_text().splitlines():
        digest, name = line.split('  ', 1)
        require(name not in digests, 'duplicate entry ' + name)
        digests[name] = digest

    def verified(name):
        path = folder / name
        with path.open('rb') as handle:
            require(hashlib.file_digest(handle, 'sha256').hexdigest() == digests[name],
                    'checksum mismatch ' + name)
        return path

    def metadata(name):
        return json.loads(verified(name).read_bytes())

    packages = {}
    for line in verified('package-manifest.tsv').read_text().splitlines():
        binary, version = line.split('\t')
        name = binary.split(':')[0]
        require(name not in packages, 'ambiguous binary ' + name)
        packages[name] = version

    # Read archive members in memory. Never extract files or execute their contents.
    with tarfile.open(verified(PREFIX + '-notices.tar.gz')) as notices:
        table = notices.extractfile('inventory.tsv').read().decode()
        inventory = list(csv.DictReader(io.StringIO(table), delimiter='\t'))
        require(len(inventory) == len(packages) and
                {x['package']: x['version'] for x in inventory} == packages,
                'inventory and installed package list differ')
        for row in inventory:
            name = row['package']
            data = notices.extractfile(name + '/copyright').read()
            require(data and hashlib.sha256(data).hexdigest() == row['copyright_sha256'],
                    'absent or incorrect notice ' + name)
        descriptors = {item['file'] for item in
                       json.load(notices.extractfile('v1-source-files.json'))}
        for name in ('media/isolinux/copyright', 'media/syslinux-common/copyright',
                     'saffroncore-wayfire-security/LICENSE', 'saffroncore-lockscreen/LICENSE',
                     'saffroncore-greeter-recovery/Debian-copyright'):
            require(notices.extractfile(name).read(), 'missing ' + name)
    descriptors.update(metadata('source-files.json'))
    descriptors.update(metadata(VERSION + '-source-files.json'))
    with tarfile.open(verified('saffroncore-2.0.1-additional-sources.tar.xz')) as first:
        descriptors.update(first.getnames())

    mappings = {}
    for item in metadata('binary-sources.json'):
        name = item['binary'].split(':')[0]
        desc = item['source'] + '_' + item['source_version'].split(':')[-1] + '.dsc'
        require(desc in descriptors and name not in mappings, 'bad source entry ' + name)
        mappings[name] = (item['version'], desc)
    for row in inventory:
        name = row['package']
        if name.startswith('saffroncore-'):
            require(row['version'] == VERSION and row['upstream_descriptor'] == SOURCE, name)
        else:
            require(mappings.pop(name, None) == (row['version'], row['upstream_descriptor']),
                    'missing or inconsistent source mapping ' + name)
    require(not mappings, 'extraneous mappings')

    with tarfile.open(verified(SOURCE)) as archive:
        def read(path):
            return archive.extractfile(PREFIX + '/' + path).read()

        require(read('VERSION').decode().strip() == VERSION, 'wrong project version')
        require(read('LICENSE') == verified('LICENSE').read_bytes(), 'license mismatch')
        for path in ('scripts/build.sh', 'scripts/package.sh', 'scripts/package-native.py',
                     'scripts/package-native-security.py', 'scripts/package-lockscreen.py',
                     'scripts/package-greeter-recovery.py', 'scripts/package-recovery.py',
                     'packages/saffroncore-native-session/root/usr/share/saffroncore/native/shell.py',
                     'packages/saffroncore-desktop/root/usr/share/saffroncore/welcome.py',
                     'vendor/wayfire-session-lock/LICENSE', 'vendor/swaylock/LICENSE',
                     'vendor/sddm/Debian-copyright'):
            require(read(path), 'missing source or notice ' + path)
        for group in ('native-migration', 'release'):
            pins = json.loads(read('packages/' + group + '-dependencies.json'))
            if group == 'native-migration':
                require(pins == metadata('native-migration-dependencies.json'), 'pins differ')
            for item in pins:
                require(packages.get(item['name']) == item['version'], 'missing ' + item['name'])
        compare_desktop(archive, verified(f'saffroncore-recovery-update_{VERSION}_all.deb'))

    groups = Counter()
    outside = []
    for row in inventory:
        section = row['section']
        area = section.split('/')[0] if '/' in section else 'main'
        if row['package'].startswith('saffroncore-'):
            area = 'SaffronCore'
        groups[area] += 1
        if area not in ('main', 'SaffronCore'):
            outside.append({key: row[key] for key in
                            ('package', 'version', 'section', 'upstream_descriptor')})
    with (ROOT / 'docs/2.2.0-non-main.tsv').open(encoding='utf-8') as file:
        require(outside == list(csv.DictReader(file, delimiter='\t')),
                'published hardware and contrib inventory differs from the signed notices')
    print(f'{len(inventory)} package notices verified. Archive areas: {dict(groups)}')
    print('Checked source indices and selected source files. No legal clearance implied.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, help='Directory of signed 2.2.0 release assets')
    audit(parser.parse_args().folder)
