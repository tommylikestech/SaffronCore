#!/usr/bin/env python3
"""Host-side QEMU test: a logged-in 1280×800 guest, probe and both uinput fixtures.
Usage: python3 tests/library-141.py /root/DISPOSABLE-VM-STATE
"""
import sys, time, json, base64
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from vm import request
state=Path(sys.argv[1])
assert state.is_dir() and (state/'qmp.sock').exists()
def guest(*command):
    job=request(state/'qga.sock', {'execute':'guest-exec','arguments':{'path':command[0],'arg':list(command[1:]),'capture-output':True}})
    for _ in range(600):
        result=request(state/'qga.sock',{'execute':'guest-exec-status','arguments':{'pid':job['pid']}})
        if result.get('exited'):
            output=base64.b64decode(result.get('out-data','')).decode()
            assert result.get('exitcode')==0, (output,base64.b64decode(result.get('err-data','')).decode())
            return output
        time.sleep(.1)
    raise TimeoutError(command)
def user(*command):return guest('runuser','-u','pilot','--','env','DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus',*command)
def probe():return json.loads(user('python3','/var/tmp/read-shell-probe.py'))
def key(key):return request(state/'qmp.sock',{'execute':'human-monitor-command','arguments':{'command-line':'sendkey '+key}},qmp=True)
def pointer(x,y,button=None):
    events=[{'type':'abs','data':{'axis':axis,'value':round(value*32767/extent)}} for axis,value,extent in [('x',x,1280),('y',y,800)]]
    if button is not None:events.append({'type':'btn','data':{'button':'left','down':button}})
    request(state/'qmp.sock',{'execute':'input-send-event','arguments':{'events':events}},qmp=True)
def drag(start,end):
    pointer(*start,True)
    for i in range(1,31):pointer(start[0]+(end[0]-start[0])*i/30,start[1]+(end[1]-start[1])*i/30);time.sleep(.016)
    pointer(*end,False);time.sleep(.5)
assert guest('cat','/sys/class/dmi/id/sys_vendor').strip()=='QEMU'
key('meta_l-a');time.sleep(.6)
assert probe()['libraryOpen']
record={}
for source,command in [('touchscreen',['python3','/var/tmp/touchscreen-gesture.py']),('touchpad',['python3','/var/tmp/touchpad-gesture.py'])]:
    pointer(650,450)
    for direction,page in [('-1',1),('-1',1),('1',0),('1',0)]:
        guest(*command,direction)
        value=probe()
        assert value['libraryOpen'] and value['libraryPage']==page and value['librarySwipe'],(source,direction,value)
    record[source]='forward/back and page bounds pass without launching an app'
drag((1000,500),(270,500));assert probe()['libraryPage']==1
drag((270,500),(1000,500));assert probe()['libraryPage']==0
record['mouse-drag']='forward/back pass'
pointer(70,120,True);pointer(70,120,False);time.sleep(.3)
assert not probe()['libraryOpen'] and not probe()['librarySwipe']
record['outside-click']='closes and disables swipe handling'
print(json.dumps(record,indent=2))
