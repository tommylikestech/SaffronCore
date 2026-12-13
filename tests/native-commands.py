#!/usr/bin/python3
"""Real process lifecycle tests for native hardware service adapters."""
from pathlib import Path
import sys,time
sys.path.insert(0, sys.argv[1] if len(sys.argv)>1 else str(Path(__file__).resolve().parents[1]/
    'packages/saffroncore-native-session/root/usr/share/saffroncore/native'))
from gi.repository import GLib
from commands import Commands

loop = GLib.MainLoop()
commands = Commands(maximum=2)
results = []
cases = [
    ("print('ready')", 32768, 2, lambda output,error: output=='ready\n' and not error),
    ("import sys;sys.stderr.write('failed');sys.exit(3)", 32768, 2, lambda output,error: output is None and error=='failed'),
    ("import sys;sys.stdout.write('A'*200000)", 4096, 2, lambda output,error: output is None and 'size limit' in error),
    ("import time;time.sleep(10)", 32768, .1, lambda output,error: output is None and 'in time' in error),
    ("import os;print(os.environ['LC_ALL'])", 32768, 2, lambda output,error: output=='C\n' and not error),
]
failed = []
def next_case():
    if not cases:
        commands.close()
        loop.quit()
        return
    code, limit, timeout, check = cases.pop(0)
    def finished(output, error):
        if not check(output, error):
            failed.append((code,output,error))
        assert not commands.jobs, 'Completed child was not reaped'
        results.append(True)
        next_case()
    commands.run([sys.executable,'-c',code], finished, limit, timeout)
GLib.idle_add(lambda: (next_case(),False)[1])
watchdog = GLib.timeout_add_seconds(8, lambda: (failed.append('watchdog'), commands.close(), loop.quit(), False)[-1])
loop.run()
GLib.source_remove(watchdog)
assert not failed, failed
assert len(results)==5
print('PASS: real child success, nonzero exit, byte limit, timeout, reaping and fixed locale')

bounded=Commands(maximum=1)
callbacks=[]
assert bounded.run([sys.executable,'-c','import time;time.sleep(10)'],lambda *_:callbacks.append('unexpected'))
assert not bounded.run([sys.executable,'-c','print(1)'],lambda output,error:callbacks.append('busy' if output is None and 'busy' in error else 'bad'))
loop=GLib.MainLoop()
deadline=time.monotonic()+3
GLib.timeout_add(100,lambda:(bounded.close(),False)[1])
def drained():
    if bounded.closed and not bounded.jobs or time.monotonic()>deadline:
        loop.quit();return False
    return True
GLib.timeout_add(20,drained)
loop.run()
assert bounded.closed and not bounded.jobs and callbacks==['busy'],callbacks
print('PASS: concurrent-job limit and close cancel/reap children without a late view callback')
