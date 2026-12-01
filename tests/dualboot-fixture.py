#!/usr/bin/python3
"""Prepare an existing real OS on an expanded disposable QEMU test disk."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
assert subprocess.check_output(['blockdev', '--getsize64', '/dev/vda'], text=True).strip() == str(80 * 1024**3)
assert 'VERSION_ID="1.3.1"' in Path('/etc/os-release').read_text()
assert subprocess.check_output(['findmnt', '-no', 'SOURCE', '/'], text=True).strip() == '/dev/vda2'
record = Path('/var/tmp/saffroncore-dualboot-before.json')
assert not record.exists()
subprocess.run(['sfdisk', '--relocate', 'gpt-bak-std', '--no-reread', '/dev/vda'], check=True)
document = Path('/home/pilot/Documents/dualboot-keep.txt')
document.parent.mkdir(exist_ok=True)
document.write_text('Existing operating system and document must survive installation alongside.\n')
os.chown(document, 1000, 1000)
os.chown(document.parent, 1000, 1000)
paths = ['/etc/os-release', '/etc/fstab', '/etc/shadow', '/boot/grub/grub.cfg', str(document)]
hashes = {p: hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths}
efi = {str(p.relative_to('/boot/efi')): hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('/boot/efi').rglob('*') if p.is_file()}
table = json.loads(subprocess.check_output(['sfdisk', '--json', '/dev/vda'], text=True))
record.write_text(json.dumps({'files': hashes, 'efi': efi, 'partition_table': table}, indent=2) + '\n')
record.chmod(0o600)
os.sync()
print('Prepared real 1.3.1 OS, preserved shared ESP and user document; 40 GiB free for a second installation.')
