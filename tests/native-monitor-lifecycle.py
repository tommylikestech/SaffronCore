#!/usr/bin/python3
"""Count actual compositor desktop surfaces across virtual output hotplug."""
from pathlib import Path
from collections import Counter
import json,os,sys,time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert os.getuid()!=0
sys.path.insert(0,'/usr/share/saffroncore/native')
from ipc import request
def state():
    rows=request('window-rules/list-views')
    return [r for r in rows if r.get('mapped') and r.get('app-id','').startswith('saffroncore-')]
def counts():return dict(Counter(r['app-id'] for r in state()))
before=counts();print(json.dumps({'before':before}),flush=True)
assert before.get('saffroncore-productivity-edge')==1,before
for index in range(4):
    ident=None
    try:
        ident=request('wayfire/create-headless-output',{'width':1024,'height':768})['output']['id']
        time.sleep(.6)
        print(json.dumps({'iteration':index,'connected':counts()}),flush=True)
    finally:
        if ident is not None:request('wayfire/destroy-headless-output',{'output-id':ident})
    time.sleep(.6)
    after=counts();print(json.dumps({'iteration':index,'removed':after}),flush=True)
    assert after==before,'Desktop surface count changed after monitor removal'
print('PASS: four real Wayfire virtual monitor connect/disconnect cycles retain exactly the original desktop surfaces',flush=True)
