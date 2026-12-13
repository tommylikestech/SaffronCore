#!/usr/bin/python3
"""Observe real user-service lifecycle in a disposable VM, without stopping its desktop."""
from pathlib import Path
import os,subprocess,sys,time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert os.getuid()!=0
sys.path.insert(0,sys.argv[1] if len(sys.argv)>1 else '/usr/share/saffroncore/native')
from session_service import SessionService
from gi.repository import GLib


def command(*args):
    return subprocess.check_output(['systemctl','--user',*args],text=True).strip()


def dispatch(seconds):
    context=GLib.MainContext.default()
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        while context.pending():context.iteration(False)
        time.sleep(.01)


unit=f'saffroncore-qa-observer-{os.getpid()}.service'
directory=Path(os.environ['XDG_RUNTIME_DIR'])/'systemd/user'
directory.mkdir(parents=True,exist_ok=True)
path=directory/unit
assert not path.exists()
path.write_text('[Service]\nType=simple\nExecStart=/usr/bin/sleep 120\nExecReload=/usr/bin/true\n')
first=second=None
events=[]
try:
    command('daemon-reload')
    command('start',unit)
    first=SessionService(unit,lambda:events.append('first'))
    second=SessionService(unit,lambda:events.append('second'))
    dispatch(.2)
    assert not events
    command('reload',unit)
    dispatch(.2)
    assert not events,'Ordinary reload must not be a failure'
    first.close()
    assert first.closed and not first.subscription and not first.owner_watch
    # Exercise actual manager reexecution, as system updates can request it.
    # This observer test does not supervise or terminate the live desktop.
    command('daemon-reexec')
    dispatch(.5)
    assert not events,'Manager reexecution must retain a running service'
    command('stop',unit)
    dispatch(.5)
    assert events==['second'],events
    assert second.closed and not second.subscription and not second.owner_watch
    try:
        inactive=SessionService(unit,lambda:None)
    except (GLib.Error,RuntimeError):
        pass
    else:
        inactive.close()
        raise AssertionError('Inactive service was accepted')
    print('PASS: real service readiness, reload, independent observers, manager reexecution, stop notification and inactive rejection')
finally:
    if first:first.close()
    if second:second.close()
    command('stop',unit)
    path.unlink()
    command('daemon-reload')
    print('Removed the disposable user-service fixture.')
