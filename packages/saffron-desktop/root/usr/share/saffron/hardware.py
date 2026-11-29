"""Read-only hardware facts shared by the GUI and diagnostics command."""
import json
import os
import platform
import subprocess
from pathlib import Path


def read(path, default="Unavailable"):
    try:
        return Path(path).read_text().strip()
    except (OSError, UnicodeError):
        return default


def command(args, timeout=8):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)
        return result.stdout.strip() if result.returncode == 0 else "Unavailable"
    except (OSError, subprocess.TimeoutExpired):
        return "Unavailable"


def snapshot():
    cpuinfo = read('/proc/cpuinfo', '')
    values = {}
    for line in cpuinfo.splitlines():
        if ':' in line:
            key, value = line.split(':', 1)
            values.setdefault(key.strip(), value.strip())
    vendor = {'GenuineIntel': 'Intel', 'AuthenticAMD': 'AMD'}.get(values.get('vendor_id'), values.get('vendor_id', 'Unknown'))
    mem = read('/proc/meminfo', '')
    memory_kib = next((int(line.split()[1]) for line in mem.splitlines() if line.startswith('MemTotal:')), 0)
    drivers = []
    for device in sorted(Path('/sys/class/drm').glob('card[0-9]*/device/driver')):
        if device.is_symlink():
            name = device.resolve().name
            if name not in drivers:
                drivers.append(name)
    pci = command(['lspci'])
    gpu = [line.split(': ', 1)[-1] for line in pci.splitlines() if any(s in line for s in ('VGA compatible', '3D controller', 'Display controller'))]
    return {
        'edition': 'Generic x86-64',
        'cpu': values.get('model name', platform.machine()),
        'vendor': vendor,
        'threads': os.cpu_count() or 1,
        'memory_gib': round(memory_kib / 1024 / 1024, 1),
        'kernel': platform.release(),
        'graphics': gpu or ['No PCI graphics adapter detected'],
        'graphics_drivers': drivers,
        'scaling_driver': read('/sys/devices/system/cpu/cpu0/cpufreq/scaling_driver'),
        'energy_preference': read('/sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference'),
        'microcode': values.get('microcode', 'Not exposed by this system'),
        'power_profile': command(['powerprofilesctl', 'get']),
        'power_profiles': command(['powerprofilesctl', 'list']),
        'session': os.environ.get('XDG_SESSION_TYPE', 'Unknown'),
        'virtualization': command(['systemd-detect-virt']),
        'zram': command(['zramctl', '--output', 'NAME,ALGORITHM,DISKSIZE,DATA,COMPR', '--noheadings']),
    }


if __name__ == '__main__':
    print(json.dumps(snapshot(), indent=2))
