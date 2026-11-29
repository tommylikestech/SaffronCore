#!/usr/bin/env python3
"""Pass a read token from stdin to the installed VM client, in memory only.

No credential is written to disk, command arguments, or tool output.
"""
import base64
import importlib.util
from pathlib import Path
import sys
import time

spec = importlib.util.spec_from_file_location('vm', Path(__file__).resolve().parents[1] / 'scripts/vm.py')
vm = importlib.util.module_from_spec(spec); spec.loader.exec_module(vm)
state = Path(sys.argv[1])
token = sys.stdin.buffer.readline().strip()
if not token:
    raise SystemExit('A private repository read token is required on stdin')
qga = state / 'qga.sock'
command = ['/usr/share/saffroncore-recovery-update/online.py', '--channel', 'testing', '--token-stdin', '--download', '/tmp/ota']
launched = vm.request(qga, {'execute': 'guest-exec', 'arguments': {
    'path': '/usr/bin/python3', 'arg': command, 'input-data': base64.b64encode(token + b'\n').decode(), 'capture-output': True}})
del token
deadline = time.monotonic() + 120
while time.monotonic() < deadline:
    result = vm.request(qga, {'execute': 'guest-exec-status', 'arguments': {'pid': launched['pid']}})
    if result.get('exited'):
        for field in ('out-data', 'err-data'):
            if field in result:
                print(base64.b64decode(result[field]).decode(errors='replace'), end='')
        raise SystemExit(result.get('exitcode', 1))
    time.sleep(0.3)
raise SystemExit('Private static-file download did not finish within two minutes')
