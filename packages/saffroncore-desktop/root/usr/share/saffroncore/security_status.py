"""Read-only, qualified security facts; no universal security score."""
import datetime
import json
from pathlib import Path
from hardware import command, read


def snapshot():
    firewall = command(['systemctl', 'is-active', 'saffroncore-firewall.service'])
    if firewall == 'active':
        firewall_text = 'Active · incoming connections are filtered'
    else:
        try:
            initial = json.loads(Path('/var/lib/saffroncore/security/firewall-default.json').read_text())
            firewall_text = initial['explanation'] if initial['initial_default'] != 'enabled' else 'Inactive · review your firewall configuration'
        except (OSError, ValueError, KeyError):
            firewall_text = 'Not configured yet · restart to apply first-boot defaults'
    apparmor = read('/sys/module/apparmor/parameters/enabled', '')
    secure_boot = command(['mokutil', '--sb-state']) if Path('/sys/firmware/efi').exists() else 'Legacy BIOS · Secure Boot is unavailable'
    root = command(['findmnt', '-n', '-o', 'SOURCE', '/']).split('[')[0]
    types = command(['lsblk', '-sno', 'TYPE', root]).split() if root.startswith('/dev/') else []
    stamp = Path('/var/lib/apt/periodic/update-success-stamp')
    checked = datetime.datetime.fromtimestamp(stamp.stat().st_mtime).astimezone().strftime('%Y-%m-%d %H:%M %Z') if stamp.exists() else 'No successful daily refresh recorded yet'
    restrictions = all(read(path, '') == value for path, value in [
        ('/proc/sys/kernel/dmesg_restrict', '1'), ('/proc/sys/kernel/kptr_restrict', '2'),
        ('/proc/sys/kernel/yama/ptrace_scope', '1'), ('/proc/sys/fs/protected_symlinks', '1')])
    return [('Firewall', firewall_text),
            ('AppArmor', 'Kernel support is enabled; coverage depends on the installed application profiles' if apparmor == 'Y' else 'Not enabled · check the kernel and AppArmor configuration'),
            ('Secure Boot', secure_boot),
            ('System-disk encryption', 'An encrypted device is present in the root filesystem path' if 'crypt' in types else 'Not detected for the root filesystem; other data disks are not assessed'),
            ('Kernel safeguards', 'Configured safeguards are active' if restrictions else 'Some safeguards differ from the defaults · restart or review administrator overrides'),
            ('Package-list refresh', checked)]
