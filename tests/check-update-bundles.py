#!/usr/bin/env python3
"""Check the delivered archive contents, not just the source recipe."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

usb, site = map(Path, sys.argv[1:])
for path in (usb, site):
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        hashes = archive.read('SHA256SUMS').decode().splitlines()
        listed = set()
        for line in hashes:
            expected, filename = line.split('  ', 1)
            assert hashlib.sha256(archive.read(filename)).hexdigest() == expected, filename
            listed.add(filename)
        assert set(archive.namelist()) == listed | {'SHA256SUMS'}
        if path == usb:
            package = next(name for name in listed if name.endswith('.deb'))
            version = package.removeprefix('saffroncore-recovery-update_').removesuffix('_all.deb')
            assert archive.read('START-HERE.txt').startswith(f'SAFFRONCORE {version} ('.encode()), 'Stale recovery guide version'
            assert package.encode() in archive.read('START-HERE.txt')
            assert package.encode() in archive.read('INSTALL-USB.sh')
            with tempfile.TemporaryDirectory() as folder:
                script = Path(folder) / 'INSTALL-USB.sh'
                script.write_bytes(archive.read('INSTALL-USB.sh'))
                subprocess.run(['bash', '-n', str(script)], check=True)
        else:
            rows = [line.split('\t') for line in archive.read('releases.txt').decode().splitlines() if line.startswith('release\t')]
            for row in rows:
                payload = archive.read(row[7])
                assert len(payload) == int(row[5]) and hashlib.sha256(payload).hexdigest() == row[6]
    print('PASS: complete archive, exact file set and every checksum:', path.name)
