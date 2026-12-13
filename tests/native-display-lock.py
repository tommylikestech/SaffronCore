#!/usr/bin/python3
"""QA coordinator supplies a real lock between Preview and Keep."""
from pathlib import Path
import json,os,select,subprocess,sys,tempfile,time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert os.getuid()!=0
sys.path.insert(0,'/usr/share/saffroncore/native')
import displays
record=Path(sys.argv[1]);assert record.parent==Path('/run/user')/str(os.getuid())
before=displays.snapshot();wanted=displays.layout(before);wanted[0]['scale']=1.25
process=None
with tempfile.TemporaryDirectory(prefix='native-display-lock-') as directory:
    try:
        process=subprocess.Popen([sys.executable,'/usr/share/saffroncore/native/display_transaction.py'],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0,
            env={**os.environ,'XDG_CONFIG_HOME':directory})
        process.stdin.write(json.dumps({'baseline':displays.digest(before),'outputs':wanted}).encode()+b'\n')
        assert select.select([process.stdout],[],[],10)[0]
        first=json.loads(process.stdout.readline());assert first['phase']=='preview',first
        record.write_text(json.dumps({'phase':'preview'}))
        deadline=time.monotonic()+12
        while not Path(str(record)+'.keep').exists() and time.monotonic()<deadline:time.sleep(.05)
        assert Path(str(record)+'.keep').exists()
        process.stdin.write(b'keep\n');process.wait(timeout=12)
        messages=[json.loads(line) for line in process.stdout.read().splitlines()]
        assert any(item['phase']=='error' and 'Unlock' in item['message'] for item in messages),messages
        assert displays.matches(displays.snapshot(),displays.layout(before))
        assert not (Path(directory)/'saffroncore/native-displays.json').exists()
        record.write_text(json.dumps({'phase':'passed','messages':messages}))
        print('PASS: locking during a real display preview rejects Keep, restores prior settings and saves nothing',flush=True)
    finally:
        if process:
            if process.poll() is None:process.terminate();process.wait(timeout=15)
            for stream in (process.stdin,process.stdout,process.stderr):stream.close()
        displays.rollback(before)
