"""Bounded inspection and APT plans for explicitly selected local packages."""
from email.parser import Parser
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile

from package_updates import APT, ENV

MAX_BYTES = 2 * 1024 * 1024 * 1024


def copy_package(fd, destination, expected_hash=None):
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= MAX_BYTES:
        raise ValueError('Choose a regular .deb file smaller than 2 GiB.')
    digest = hashlib.sha256()
    count = 0
    with os.fdopen(os.dup(fd), 'rb') as source, open(destination, 'xb') as target:
        os.chmod(destination, 0o600)
        while chunk := source.read(1024 * 1024):
            count += len(chunk)
            if count > MAX_BYTES:
                raise ValueError('Package size exceeded the limit.')
            target.write(chunk)
            digest.update(chunk)
        target.flush()
        os.fsync(target.fileno())
    if count != info.st_size:
        raise ValueError('The package changed while it was being read. Open it again.')
    result = digest.hexdigest()
    if expected_hash and result != expected_hash:
        raise ValueError('The package changed after inspection. Nothing was installed.')
    return result


def bounded_command(args, timeout=40):
    # A malformed control archive must not fill memory or an unlimited log.
    with tempfile.TemporaryFile() as output:
        result = subprocess.run(['/usr/bin/prlimit', '--as=536870912', '--cpu=30', '--fsize=2097152', '--', *args],
                                stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,
                                env=ENV, timeout=timeout)
        output.seek(0)
        text = output.read(2097153).decode('utf-8', errors='replace')
    if result.returncode or len(text) > 2097152:
        raise ValueError(text[-6000:].strip() or 'The package could not be inspected.')
    return text


def inspect_package(path):
    fields = Parser().parsestr(bounded_command(['dpkg-deb', '--field', str(path)]))
    name, version, architecture = (fields.get(key, '').strip() for key in ('Package', 'Version', 'Architecture'))
    if not re.fullmatch(r'[a-z0-9][a-z0-9+.-]{1,127}', name) or not version or len(version) > 200:
        raise ValueError('The file does not contain valid Debian package metadata.')
    architectures = {'all', bounded_command(['dpkg', '--print-architecture']).strip()}
    architectures.update(bounded_command(['dpkg', '--print-foreign-architectures']).split())
    if architecture not in architectures:
        raise ValueError('This package targets an architecture that is not enabled on this computer: ' + architecture)
    if name in ('saffroncore-desktop', 'saffron-desktop'):
        raise ValueError('Use the complete SaffronCore USB update bundle or System Update to update the desktop safely on restart.')
    return {'name': name, 'version': version, 'architecture': architecture,
            'description': fields.get('Description', '').splitlines()[0][:300] if fields.get('Description') else 'Local Debian package'}


def package_plan(path):
    output = bounded_command(APT + ['--simulate', '--no-remove', '--reinstall', 'install', str(path)])
    changes = []
    for line in output.splitlines():
        if line.startswith('Remv '):
            raise ValueError('This package would remove installed software. Installation was stopped.')
        match = re.match(r'^Inst (\S+)(?: \[([^]]+)\])? \((\S+)', line)
        if match:
            changes.append({'name': match[1], 'installed': match[2] or None, 'version': match[3]})
    if not changes:
        raise ValueError('APT found no installation to perform.')
    return sorted(changes, key=lambda item: item['name'])


def plan_hash(plan):
    import json
    return hashlib.sha256(json.dumps(plan, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
