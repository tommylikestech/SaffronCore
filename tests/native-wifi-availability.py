#!/usr/bin/python3
"""Real NetworkManager or secret-agent loss/recovery against the isolated QA AP."""
from pathlib import Path
import json,os,sys
assert os.getuid()!=0 and Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert Path('/sys/module/mac80211_hwsim').exists()
import gi
gi.require_version('Gtk','4.0');gi.require_version('Adw','1')
from gi.repository import Adw,GLib
sys.path.insert(0,'/usr/share/saffroncore/native')
from wifi_settings import WifiDialog
Adw.init()
record=Path(sys.argv[1]);assert not record.exists()
kind=sys.argv[2];assert kind in ('agent','service')
dialog=WifiDialog(lambda:None)
model=dialog.wifi
loop=GLib.MainLoop();phase='starting';events=[];failure=[]
def changed():
 global phase
 try:
  dialog.render()
  available=model.agent if kind=='agent' else model.available
  ready=model.available and model.devices and model.agent and model.hardware_enabled and model.enabled and not model.operation
  if phase=='starting' and ready:phase='ready'
  elif phase=='ready' and not available:phase='unavailable'
  elif phase=='unavailable' and available and ready:phase='recovered'
  if phase=='unavailable':
   if kind=='agent':
    row=next(r for r in model.devices if r['name']=='wlan0')
    item=next(a for a in row['networks'] if a['name']=='SaffronCore QA WPA3')
    assert not item['profile'],'Forget the QA WPA3 profile before this failure test'
    assert not dialog.rows[(row['path'],item['key'])]['button'].get_sensitive()
    assert not model.connect(row['path'],item['key'],'')
    assert 'network password service' in dialog.status.get_subtitle()
   else:
    assert not model.devices and not dialog.enabled.get_sensitive()
    assert dialog.status.get_title()=='Network service unavailable'
  if phase in ('ready','recovered') and ready:
   assert dialog.enabled.get_sensitive()
   assert dialog.status.get_title()!='Network service unavailable'
  if len(events)<32:events.append({'phase':phase,'network_available':model.available,'agent_available':model.agent,'adapters':len(model.devices)})
  record.write_text(json.dumps({'phase':phase,'events':events},indent=2));record.chmod(0o600)
  if phase=='recovered':loop.quit()
 except Exception as error:
  failure.append(str(error));loop.quit()
model.changed=changed
timer=GLib.timeout_add_seconds(40,lambda:(loop.quit(),False)[1])
try:
 loop.run()
 assert not failure and phase=='recovered',(phase,failure)
 print('PASS: real '+kind+' loss/recovery updates native Home controls without substituting stale state or starting a protected connection without its password agent')
finally:
 GLib.source_remove(timer);dialog.cleanup()
 assert not model.handlers and not model.watched and not model.agent_watch and not model.timer
