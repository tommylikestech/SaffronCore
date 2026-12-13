#!/usr/bin/python3
"""Real Wayfire headless hotplug, arrangement and preview recovery; no physical claim."""
from pathlib import Path
import json,os,select,subprocess,sys,tempfile
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert os.getuid()!=0
sys.path.insert(0,'/usr/share/saffroncore/native')
import displays
from ipc import request
original=displays.snapshot()
assert len(original)==1
created=request('wayfire/create-headless-output',{'width':1024,'height':768})
ident=created['output']['id']
process=None
try:
    before=displays.snapshot();assert len(before)==2
    desired=displays.layout(before)
    headless=next(item for item in desired if item['name'].startswith('HEADLESS'))
    physical=next(item for item in desired if item['name']=='Virtual-1')
    physical['scale']=1.25
    headless.update(x=displays.size(physical)[0],y=0)
    with tempfile.TemporaryDirectory(prefix='native-display-hotplug-') as directory:
        process=subprocess.Popen([sys.executable,'/usr/share/saffroncore/native/display_transaction.py'],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0,
            env={**os.environ,'XDG_CONFIG_HOME':directory})
        process.stdin.write(json.dumps({'baseline':displays.digest(before),'outputs':desired}).encode()+b'\n')
        assert select.select([process.stdout],[],[],15)[0]
        first=json.loads(process.stdout.readline());assert first['phase']=='preview',first
        assert displays.matches(displays.snapshot(),desired)
        if len(sys.argv)>1 and sys.argv[1]=='remove':
            request('wayfire/destroy-headless-output',{'output-id':ident});ident=None
            process.stdin.write(b'keep\n')
            process.wait(timeout=15)
            messages=[json.loads(line) for line in process.stdout.read().splitlines()]
            assert any(item['phase']=='error' and 'changed' in item['message'] for item in messages),messages
            assert displays.matches(displays.snapshot(),displays.layout(original))
            assert not (Path(directory)/'saffroncore/native-displays.json').exists()
            print('PASS: monitor removal during preview rejects Keep and restores the remaining display',flush=True)
        else:
            process.stdin.write(b'revert\n');process.wait(timeout=15)
            assert displays.matches(displays.snapshot(),displays.layout(before))
            print('PASS: two real compositor outputs change scale/arrangement together and revert',flush=True)
finally:
    if process:
        if process.poll() is None:process.terminate();process.wait(timeout=15)
        for stream in (process.stdin,process.stdout,process.stderr):stream.close()
    if ident is not None:request('wayfire/destroy-headless-output',{'output-id':ident})
    displays.rollback(original)
