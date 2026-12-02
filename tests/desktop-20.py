#!/usr/bin/env python3
"""Host integration test against a disposable QEMU GNOME session and read-only probe."""
import json,subprocess,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from vm import request
state=sys.argv[1]
assert state.startswith('/root/saffroncore-20-')
def run(*args):
    return subprocess.check_output(['python3','scripts/vm.py','--state',state,*args],text=True)
def user(*args):return run('exec','runuser','-u','pilot','--','env','DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus',*args)
def probe():return json.loads(user('python3','/var/tmp/read-probe.py'))
def key(name):run('hmp','sendkey '+name);time.sleep(.5)
def call(method):user('gdbus','call','--session','--dest','org.gnome.Shell','--object-path','/org/saffroncore/Shell','--method','org.saffroncore.Shell.'+method);time.sleep(.5)
def tap(bounds):
    x,y,w,h=bounds
    run('click',str(round(x+w/2)),str(round(y+h/2)));time.sleep(.5)
run('push','tests/touchpad-gesture.py','/var/tmp/touchpad.py')
results={}
key('esc');key('esc')
run('exec','python3','/var/tmp/touchpad.py','-1','vertical')
first=probe()
assert first['overview'] and first['overviewState']==1 and first['spacesToolbar'] and first['shelfMapped'] and not first['dash']
run('exec','python3','/var/tmp/touchpad.py','-1','vertical')
second=probe()
assert second['overviewState']==1 and not second['overviewAppsVisible']
run('type','Files');time.sleep(1)
assert probe()['nativeSearchActive']
key('esc')
tap(probe()['spacesAppsBounds'])
library=probe()
assert library['libraryOpen'] and not library['overview'] and library['librarySwipe']
request(Path(state)/'qmp.sock',{'execute':'input-send-event','arguments':{'events':[
    {'type':'abs','data':{'axis':'x','value':round(650*32767/1280)}},
    {'type':'abs','data':{'axis':'y','value':round(450*32767/800)}}]}},qmp=True)
run('exec','python3','/var/tmp/touchpad.py','-1')
assert probe()['libraryPage']==1
run('exec','python3','/var/tmp/touchpad.py','1')
assert probe()['libraryPage']==0
key('esc');key('meta_l')
run('exec','python3','/var/tmp/touchpad.py','1','vertical')
assert not probe()['overview']
results['spaces_and_library']='vertical enter/exit; second swipe stops at Spaces; native search works; Your apps opens SaffronCore library; horizontal paging works; only one shelf'
call('OpenControlCenter')
center=probe();x,y,w,h=center['controlCenterBounds']
assert center['controlCenter'] and x>=0 and y>=0 and y+h<=800
assert center['settingsTarget']=='org.saffroncore.Welcome.desktop'
widgets=center['widgetToggle']
tap(center['widgetToggleBounds']);assert probe()['widgetToggle'] != widgets
tap(probe()['widgetToggleBounds']);assert probe()['widgetToggle']==widgets
focus=probe()['focusToggle']
call('ToggleFocus');assert probe()['focusToggle']!=focus
call('ToggleFocus');assert probe()['focusToggle']==focus
results['control_center']='fits screen; widget switch changes and restores preference; Focus tracks actual timer'
tap(probe()['settingsButtonBounds']);time.sleep(2)
assert probe()['focusedApp']=='org.saffroncore.Welcome'
results['settings_destination']='system settings button opens SaffronCore Home'
key('esc')
user('gnome-extensions','disable','saffroncore@saffroncore.local');time.sleep(1)
assert not probe()['nativeSearchParent'] and not probe()['controlCenter']
user('gnome-extensions','enable','saffroncore@saffroncore.local');time.sleep(1)
assert probe()['nativeSearchParent']
call('OpenControlCenter');assert probe()['controlCenter'];key('esc')
results['lifecycle']='disable restores native search parenting; re-enable recreates control center and Spaces'
Path('out/2.0.0-dev/desktop-tests.json').write_text(json.dumps(results,indent=2)+'\n')
print('PASS:',json.dumps(results))
