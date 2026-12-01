#!/usr/bin/python3
"""Local-package trust boundaries, in a disposable installed QEMU guest only."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
assert os.geteuid() == 0
sys.path.insert(0, '/usr/share/saffroncore-recovery-update')
from local_package import inspect_package, package_plan, plan_hash

base = Path('/var/tmp/saffroncore-local-package-qa')
base.mkdir(exist_ok=True)
root = base / 'root'
(root / 'DEBIAN').mkdir(parents=True, exist_ok=True)
(root / 'DEBIAN/control').write_text('Package: saffroncore-qa-local\nVersion: 1.0\nArchitecture: all\nMaintainer: QA <qa@example.invalid>\nDescription: Disposable local installer test\n')
(root / 'usr/share/saffroncore-qa-local').mkdir(parents=True, exist_ok=True)
(root / 'usr/share/saffroncore-qa-local/installed.txt').write_text('Local package installed\n')
package = base / 'saffroncore-qa-local_1.0_all.deb'
subprocess.run(['dpkg-deb', '--root-owner-group', '--build', str(root), str(package)], check=True)
digest = hashlib.sha256(package.read_bytes()).hexdigest()
plan = plan_hash(package_plan(package))
helper = '/usr/libexec/saffroncore-package-install'
env = dict(os.environ, PKEXEC_UID='1000')

def rejected(path, sha, reviewed, reason, unprivileged=False):
    args = [helper, str(path), sha, reviewed]
    if unprivileged:
        args = ['runuser', '-u', 'pilot', '--', *args]
    result = subprocess.run(args, env=env, capture_output=True, text=True, timeout=50)
    assert result.returncode, (reason, result.stdout)
    assert not Path('/usr/share/saffroncore-qa-local/installed.txt').exists()
    print('PASS:', reason, result.stderr.strip())

rejected(package, digest, plan, 'unprivileged execution denied', True)
rejected(package, '0' * 64, plan, 'changed package bytes denied')
rejected(package, digest, '0' * 64, 'changed dependency plan denied')
link = base / 'symlink.deb'
link.symlink_to(package)
rejected(link, digest, plan, 'symlink denied')
fifo = base / 'fifo.deb'
os.mkfifo(fifo)
rejected(fifo, digest, plan, 'non-regular file denied without blocking')
with tempfile.TemporaryDirectory(dir='/root') as folder:
    private = Path(folder) / 'root-only.deb'
    private.write_bytes(package.read_bytes())
    rejected(private, digest, plan, 'requester cannot read root-only file')
print(json.dumps({'package': str(package), 'sha256': digest, 'plan': plan}))
print('Ready for actual GUI inspection, administrator authentication and install.')
