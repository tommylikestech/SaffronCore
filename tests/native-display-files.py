#!/usr/bin/python3
"""Real user-file handling must preserve unknown data and never block login."""
from pathlib import Path
import json,os,stat,sys,tempfile,time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert os.getuid()!=0
temporary=tempfile.TemporaryDirectory(prefix='native-display-files-')
os.environ['XDG_CONFIG_HOME']=temporary.name
sys.path.insert(0,'/usr/share/saffroncore/native')
import displays
before=displays.snapshot()
path=displays.CONFIG;path.parent.mkdir()
def rejected():
    started=time.monotonic()
    try:displays.read_saved()
    except (ValueError,OSError):pass
    else:raise AssertionError('Unsafe or unsupported file was accepted')
    assert time.monotonic()-started<1,'Reading a saved display file blocked'
try:
    assert displays.read_saved() is None and not displays.restore_saved()
    for data in (b'{"version":99,"keep":"future settings"}',b'{"version":true}',b'x'*65537,b'{bad json',b'\xff'):
        path.write_bytes(data);rejected();assert path.read_bytes()==data;path.unlink()
    target=Path(temporary.name)/'unrelated';target.write_text('preserve unrelated user data')
    path.symlink_to(target);rejected()
    try:displays.save(before,displays.layout(before))
    except ValueError:pass
    else:raise AssertionError('Saving followed a symbolic link')
    assert path.is_symlink() and target.read_text()=='preserve unrelated user data';path.unlink()
    os.mkfifo(path);rejected();assert stat.S_ISFIFO(path.lstat().st_mode);path.unlink()
    path.mkdir();rejected();assert path.is_dir();path.rmdir()
    print('PASS: missing, future, boolean-version, oversized, malformed, non-UTF8, symlink, FIFO and directory settings files handled without mutation or blocking',flush=True)
    path.write_text(json.dumps({'version':1,'future-option':{'preserve':['custom',123]}}))
    displays.save(before,displays.layout(before))
    saved=json.loads(path.read_text())
    assert saved['future-option']=={'preserve':['custom',123]}
    assert path.stat().st_mode & 0o777==0o600
    saved['identity']=[['disconnected-output',['make','model','serial']]]
    path.write_text(json.dumps(saved));original=path.read_bytes()
    assert not displays.restore_saved()
    assert path.read_bytes()==original
    assert displays.matches(displays.snapshot(),displays.layout(before))
    print('PASS: confirmed settings preserve unknown keys, use private permissions and do not apply to a different monitor topology',flush=True)
finally:
    temporary.cleanup()
