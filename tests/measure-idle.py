#!/usr/bin/python3
"""Read-only guest memory and a five-second GNOME Shell CPU sample."""
import json
import os
from pathlib import Path
import pwd
import sys
import time

uid = pwd.getpwnam(sys.argv[1] if len(sys.argv) > 1 else 'pilot').pw_uid
shell = None
for process in Path('/proc').iterdir():
    if not process.name.isdigit():
        continue
    try:
        if (process/'comm').read_text().strip() == 'gnome-shell' and process.stat().st_uid == uid:
            shell = process
            break
    except (FileNotFoundError, PermissionError):
        pass
assert shell is not None, 'The logged-in GNOME session must be running'

def ticks():
    fields = (shell/'stat').read_text().split(') ',1)[1].split()
    return int(fields[11]) + int(fields[12])

before = ticks()
start = time.monotonic()
time.sleep(5)
cpu = (ticks() - before) / os.sysconf('SC_CLK_TCK') / (time.monotonic() - start) * 100
memory = {line.split(':')[0]: int(line.split()[1]) for line in Path('/proc/meminfo').read_text().splitlines()}
smaps = {line.split(':')[0]: int(line.split()[1]) for line in (shell/'smaps_rollup').read_text().splitlines()[1:]}
data = {'guest_ram_mib': round(memory['MemTotal']/1024,1),
        'used_excluding_available_mib': round((memory['MemTotal']-memory['MemAvailable'])/1024,1),
        'shell_pss_mib': round(smaps['Pss']/1024,1), 'shell_rss_mib': round(smaps['Rss']/1024,1),
        'shell_cpu_percent_one_core_5s': round(cpu,2),
        'kernel': os.uname().release,
        'environment': 'QEMU/KVM, 4 vCPUs, VirtIO graphics with software rendering; not an Acer hardware benchmark'}
print(json.dumps(data,indent=2))
Path('/var/tmp/saffroncore-idle.json').write_text(json.dumps(data,indent=2)+'\n')
