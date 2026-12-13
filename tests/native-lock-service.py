#!/usr/bin/python3
"""Installed PAM locker lifecycle, in a disposable native-session VM.

Leaves the session locked for the coordinator to authenticate normally.
Never supplies a credential, bypasses PAM or asks the compositor to unlock.
"""
import json, os, signal, subprocess, sys, time
from pathlib import Path
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
assert os.getuid() != 0
sys.path.insert(0, '/usr/share/saffroncore/native')
from ipc import request

unit = 'saffroncore-native-lockscreen.service'
def control(*args):
    return subprocess.check_output(['systemctl', '--user', *args], text=True).strip()
def properties():
    return dict(line.split('=', 1) for line in control('show', unit,
        '-p', 'MainPID', '-p', 'ActiveState', '-p', 'NRestarts').splitlines())
def locked():
    return request('saffroncore/session-state')['locked']

start = time.monotonic()
subprocess.run(['saffroncore-native-lock'], check=True, timeout=20)
elapsed = time.monotonic() - start
assert locked()
initial = properties()
assert initial['ActiveState'] == 'active' and int(initial['MainPID']) > 0, initial
subprocess.run(['saffroncore-native-lock'], check=True, timeout=5)
assert properties()['MainPID'] == initial['MainPID'], 'Duplicate lock created another client'
events = []
for signum in (signal.SIGUSR1, signal.SIGTERM, signal.SIGKILL):
    control('reset-failed', unit)  # Each independent crash case gets its own retry budget.
    before = int(properties()['MainPID'])
    os.kill(before, signum)
    start = time.monotonic()
    samples = 0
    while time.monotonic() - start < 4:
        assert locked(), f'Session exposed after {signum.name}'
        samples += 1
        time.sleep(.05)
    after = properties()
    assert after['ActiveState'] == 'active' and int(after['MainPID']) not in (0, before), after
    events.append({'signal': signum.name, 'locked_samples': samples, 'recovered': True})
print(json.dumps({'result': 'PASS', 'initial_ack_seconds': round(elapsed, 3),
    'duplicate_kept_client': True, 'crashes': events,
    'limits': 'Virtual compositor; lock-state samples at 50 ms are not a physical pixel proof.'}, indent=2))
