#!/usr/bin/env python3
"""Real-shell spacing regression; disposable installed QEMU guest and probe only."""
import json, subprocess, sys, time
from pathlib import Path
state=sys.argv[1]
assert state.startswith('/root/saffroncore-201-')
def run(*args):return subprocess.check_output(['python3','scripts/vm.py','--state',state,*args],text=True)
assert run('exec','cat','/sys/class/dmi/id/sys_vendor').strip()=='QEMU'
def user(*args):return run('exec','runuser','-u','pilot','--','env','DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus',*args)
schema='org.gnome.shell.extensions.saffroncore'
keys=['show-desktop-cards','show-productivity-bar','productivity-auto-hide','productivity-position','widget-position','focus-until']
saved={key:user('gsettings','get',schema,key).strip() for key in keys}
scaling=user('gsettings','get','org.gnome.desktop.interface','text-scaling-factor').strip()
def setting(key,value):user('gsettings','set',schema,key,str(value))
records=[]
try:
 for key in ['show-desktop-cards','show-productivity-bar']:setting(key,'true')
 setting('productivity-auto-hide','false')
 for scale in ['1.0','1.25']:
  user('gsettings','set','org.gnome.desktop.interface','text-scaling-factor',scale)
  for position in ['left','right']:
   setting('productivity-position',position);setting('widget-position',position)
   for active in [False,True]:
    setting('focus-until',str(int(time.time())+60 if active else 0));time.sleep(.6)
    p=json.loads(user('python3','/var/tmp/read-probe.py'))
    assert p['barMapped'] and p['cards'],p
    gap=p['cardsY']-p['barY']-p['barHeight']-10
    assert gap>=8,(scale,position,active,gap,p)
    records.append({'text_scale':scale,'position':position,'focus_active':active,'gap_pixels':gap})
finally:
 for key,value in saved.items():setting(key,value)
 user('gsettings','set','org.gnome.desktop.interface','text-scaling-factor',scaling)
Path('out/saffroncore-2.0.1-release/card-layout.json').write_text(json.dumps(records,indent=2)+'\n')
print('PASS: desktop cards clear the activity/notification bar at left/right, idle/Focus and 100%/125% text size')
