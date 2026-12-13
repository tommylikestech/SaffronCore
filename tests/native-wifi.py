#!/usr/bin/python3
"""Real NetworkManager/GTK backend lifecycle against the isolated QA Wi-Fi AP."""
from pathlib import Path
import os,sys,time
assert os.getuid()!=0 and Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert Path('/sys/module/mac80211_hwsim').exists()
import gi
gi.require_version('Gtk','4.0');gi.require_version('Adw','1');gi.require_version('NM','1.0')
from gi.repository import Adw,GLib,NM
sys.path.insert(0,'/usr/share/saffroncore/native')
from wifi import Wifi
Adw.init()
model=Wifi(lambda:None)
def wait(predicate, seconds=35):
 deadline=time.monotonic()+seconds
 while time.monotonic()<deadline:
  while GLib.MainContext.default().pending():GLib.MainContext.default().iteration(False)
  if predicate():return
  time.sleep(.01)
 raise AssertionError((model.error,model.devices))
def current():return next((r for r in model.devices if r['name']=='wlan0'),None)
def network():return next((a for a in current()['networks'] if a['name']=='SaffronCore QA Wi-Fi'),None)
try:
 wait(lambda:current() and current()['connected'] and network())
 row,item=current(),network()
 assert model.agent and model.enabled and model.hardware_enabled
 assert item['security']=='WPA2 Personal' and item['profiles'] and item['active']
 profile=item['profiles'][0]
 path,key=row['path'],item['key']
 assert not model.disconnect(path,'not-the-current-uuid')
 assert not model.forget(path,key,profile['path'],profile['uuid'])
 assert not model.connect(path,'not-a-network',profile['path'])
 assert not model.connect(path,key,'/not/a/profile')
 assert not model.connect(path,key,'') # Do not duplicate a profile created during confirmation.
 assert model.scan(path)
 wait(lambda:not model.operation)
 assert model.disconnect(path,row['active'])
 wait(lambda:not model.operation and not current()['active'])
 assert not model.error,model.error
 print('PASS: real scan, stale-target guards and disconnect; active profiles cannot be forgotten',flush=True)
 assert model.connect(path,key,profile['path'])
 wait(lambda:not model.operation and current()['connected'],45)
 assert not model.error,model.error
 print('PASS: saved agent-owned profile reconnects through the real keyring without a new password prompt',flush=True)
 assert model.set_enabled(False)
 wait(lambda:not model.operation and not model.enabled and not current()['connected'])
 assert model.set_enabled(True)
 wait(lambda:not model.operation and model.enabled)
 assert not model.error,model.error
 print('PASS: real Wi-Fi radio off/on; the same-kernel AP fixture is restored separately after radio-off disables it',flush=True)
finally:
 if model.available and not model.enabled:
  model.set_enabled(True)
  wait(lambda:model.enabled)
 model.close()
 assert not model.handlers and not model.watched and not model.timer and not model.ready_timer and not model.agent_watch
print('PASS: model cleanup disconnects handlers, cancels timers and releases the agent-name watch')
