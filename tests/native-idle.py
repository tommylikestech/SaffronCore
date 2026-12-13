#!/usr/bin/python3
"""Read-only, comparable 30-second session samples. Run as root in a QA VM."""
import json
import os
from pathlib import Path
import pwd
import sys
import time

uid = pwd.getpwnam(sys.argv[1] if len(sys.argv) > 1 else 'pilot').pw_uid

def snapshot():
    result = {}
    for proc in Path('/proc').iterdir():
        try:
            if not proc.name.isdigit() or proc.stat().st_uid != uid:
                continue
            fields = (proc/'stat').read_text().split(') ', 1)[1].split()
            memory = dict(line.split(':', 1) for line in (proc/'smaps_rollup').read_text().splitlines()[1:])
            result[proc.name] = {'name': (proc/'comm').read_text().strip(),
                'ticks': int(fields[11]) + int(fields[12]),
                'pss_kib': int(memory['Pss'].split()[0])}
        except (OSError, ValueError, KeyError):
            continue
    return result

samples = []
for _ in range(3):
    before = snapshot()
    start = time.monotonic()
    time.sleep(10)
    after = snapshot()
    elapsed = time.monotonic() - start
    cpu = sum(max(0, p['ticks'] - before[pid]['ticks']) for pid, p in after.items() if pid in before)
    memory = {line.split(':')[0]: int(line.split()[1]) for line in Path('/proc/meminfo').read_text().splitlines()}
    samples.append({'duration_s': round(elapsed, 3),
        'user_pss_mib': round(sum(p['pss_kib'] for p in after.values())/1024, 2),
        'user_cpu_percent_one_core': round(cpu/os.sysconf('SC_CLK_TCK')/elapsed*100, 2),
        'guest_used_excluding_available_mib': round((memory['MemTotal']-memory['MemAvailable'])/1024, 2),
        'processes': after})
print(json.dumps({'kernel': os.uname().release, 'samples': samples,
    'limits': 'QEMU/KVM 4 vCPU, 6 GiB, VirtIO software graphics; no physical battery, latency or GPU claim. CPU excludes processes that exit during a sample.'}, indent=2))
