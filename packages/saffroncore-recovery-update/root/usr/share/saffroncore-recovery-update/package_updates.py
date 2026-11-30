"""Fixed Debian maintenance commands shared by the privileged updater."""
import os
from pathlib import Path
import subprocess
import re

ENV = {'PATH': '/usr/sbin:/usr/bin:/sbin:/bin', 'LC_ALL': 'C', 'HOME': '/root',
       'DEBIAN_FRONTEND': 'noninteractive', 'NEEDRESTART_MODE': 'a'}
APT = ['apt-get', '-o', 'DPkg::Lock::Timeout=120', '-o', 'Acquire::Retries=2',
       '-o', 'Acquire::http::Timeout=30', '-o', 'Acquire::https::Timeout=30',
       '-o', 'Dpkg::Options::=--force-confdef', '-o', 'Dpkg::Options::=--force-confold']


def platform_check():
    installed = subprocess.run(['dpkg-query', '-W', '-f=${db:Status-Status}', 'saffroncore-desktop'],
                               text=True, capture_output=True, env=ENV)
    if installed.returncode or installed.stdout != 'installed':
        raise ValueError('An installed SaffronCore desktop is required.')
    if (not Path('/etc/debian_version').read_text().startswith('13')
            or subprocess.check_output(['dpkg', '--print-architecture'], text=True, env=ENV).strip() != 'amd64'):
        raise ValueError('This updater requires SaffronCore on Debian 13, Intel/AMD 64-bit.')
    if 'boot=live' in Path('/proc/cmdline').read_text().split() or Path('/proc/1/comm').read_text().strip() != 'systemd':
        raise ValueError('Start the installed system normally; updates cannot run in a live session.')


def check_packages(log):
    args = APT + ['-o', 'APT::Update::Error-Mode=any', 'update']
    result = subprocess.run(args, env=ENV, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
    log.flush(); os.fsync(log.fileno())
    if result.returncode:
        raise RuntimeError('Package lists could not be refreshed. Nothing was installed. View the update log.')
    plan = subprocess.check_output(APT + ['--simulate', '--with-new-pkgs', '--no-remove', 'upgrade'], text=True, env=ENV)
    packages = []
    for line in plan.splitlines():
        if line.startswith('Remv '):
            raise RuntimeError('The package plan requires removals; automatic installation was stopped.')
        match = re.match(r'^Inst (\S+)(?: \[([^]]+)\])? \((\S+)', line)
        if match:
            packages.append({'name': match[1], 'installed': match[2] or 'new dependency', 'available': match[3]})
    return packages


def upgrade_packages(log):
    # Preserve the installer's policy during subsequent Debian bootloader updates.
    subprocess.run(['debconf-set-selections'], input=(
        'grub-efi-amd64 grub2/update_nvram boolean false\n'
        'grub-efi-amd64 grub2/force_efi_extra_removable boolean false\n'),
        text=True, check=True, env=ENV, stdout=log, stderr=log)
    for args in [APT + ['-o', 'APT::Update::Error-Mode=any', 'update'],
                 APT + ['--yes', '--with-new-pkgs', '--no-remove', 'upgrade']]:
        log.write('\n' + ' '.join(args) + '\n'); log.flush()
        # Inhibit ordinary desktop shutdown/sleep while APT is changing files.
        result = subprocess.run(['systemd-inhibit', '--what=shutdown:sleep', '--mode=block',
                                 '--who=SaffronCore', '--why=Installing Debian package updates', *args],
                                env=ENV, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
        log.flush(); os.fsync(log.fileno())
        if result.returncode:
            raise RuntimeError('Debian package updates did not finish. Some packages may have changed. '
                               'No SaffronCore restart update was scheduled. Open System Update → View update log before retrying.')
    audit = subprocess.check_output(['dpkg', '--audit'], text=True, env=ENV).strip()
    if audit:
        log.write(audit + '\n'); log.flush()
        raise RuntimeError('Debian reports unfinished package configuration. Check the update log.')
    return 'Debian package updates finished. Held packages and upgrades requiring removals may remain; see the update log.'
