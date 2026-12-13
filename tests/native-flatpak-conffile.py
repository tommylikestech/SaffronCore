#!/usr/bin/python3
"""Destructive repository lifecycle QA: disposable VM with no Flatpak apps only."""
import configparser
import hashlib
import os
from pathlib import Path
import subprocess
import sys

assert os.geteuid() == 0
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
package = Path(sys.argv[1]).resolve(strict=True)
assert package.parent == Path('/var/tmp/saffroncore-alpha10-packages')
assert package.name == 'saffroncore-native-session_2.2.0~alpha10_all.deb'

def call(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.STDOUT, timeout=30)

def flatpak(*args):
    return call('unshare', '--net', 'flatpak', '--system', *args)

assert not flatpak('list', '--columns=application').strip(), 'Use a clean disposable Flatpak installation'
definition = Path('/etc/flatpak/remotes.d/flathub.flatpakrepo')
original = definition.read_bytes()
assert hashlib.sha256(original).hexdigest() == '3371dd250e61d9e1633630073fefda153cd4426f72f4afa0c3373ae2e8fea03a'
assert str(definition) in call('dpkg-deb', '-I', str(package), 'conffiles')
assert flatpak('remotes', '--columns=name,url').strip() == 'flathub\thttps://dl.flathub.org/repo/'
config = configparser.ConfigParser(interpolation=None)
config.read('/var/lib/flatpak/repo/config')
for option in ('gpg-verify', 'gpg-verify-summary'):
    assert config['remote "flathub"'].getboolean(option)
assert Path('/var/lib/flatpak/repo/flathub.trustedkeys.gpg').stat().st_size

try:
    edited = original + b'\n# Local administrator conffile preservation QA\n'
    definition.write_bytes(edited)
    print(call('dpkg', '-i', str(package)))
    assert definition.read_bytes() == edited
    definition.unlink()
    print(call('dpkg', '-i', str(package)))
    assert not definition.exists(), 'Package restored an explicitly deleted conffile'
    definition.write_bytes(original)
    definition.chmod(0o644)
    flatpak('remote-delete', 'flathub')
    assert not flatpak('remotes', '--show-disabled', '--columns=name').strip()
    print(call('dpkg', '-i', str(package)))
    assert not flatpak('remotes', '--show-disabled', '--columns=name').strip()
finally:
    definition.write_bytes(original)
    definition.chmod(0o644)
    # Explicit QA choice to restore the default for subsequent sandbox tests.
    flatpak('remote-add', '--if-not-exists', 'flathub', str(definition))

print('PASS: actual installed Flatpak signatures enabled; dpkg reinstall preserves conffile edit/deletion and repository removal; explicit QA restore completed offline')
