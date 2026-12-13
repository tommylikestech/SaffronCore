#!/usr/bin/python3
"""Switch real saved Wi-Fi networks without mistaking old device events for failure."""
from pathlib import Path
import os,sys,time
assert os.getuid()!=0 and Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert Path('/sys/module/mac80211_hwsim').exists()
import gi
gi.require_version('NM','1.0')
from gi.repository import GLib
sys.path.insert(0,'/usr/share/saffroncore/native')
from wifi import Wifi
model=Wifi(lambda:None)
def current():return next((r for r in model.devices if r['name']=='wlan0'),None)
def wait(predicate,seconds=40):
 deadline=time.monotonic()+seconds
 while time.monotonic()<deadline:
  while GLib.MainContext.default().pending():GLib.MainContext.default().iteration(False)
  assert not model.error,model.error
  if predicate():return
  time.sleep(.01)
 raise AssertionError('Wireless switch did not complete')
try:
 names=('SaffronCore QA Wi-Fi','SaffronCore QA Enhanced Open','SaffronCore QA Open')
 wait(lambda:current() and set(names).issubset({a['name'] for a in current()['networks']}))
 for name in names:
  row=current();item=next(a for a in row['networks'] if a['name']==name)
  assert item['profile'] and not item['active']
  expected=item['profiles'][0]['uuid']
  assert model.connect(row['path'],item['key'],item['profile'])
  wait(lambda:not model.operation and current()['connected'] and current()['active']==expected)
  print('PASS: real saved-network switch to '+name,flush=True)
finally:
 model.close()
 assert not model.handlers and not model.watched and not model.timer
print('PASS: switching completed and the model closed cleanly',flush=True)
