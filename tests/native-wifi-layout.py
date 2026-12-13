#!/usr/bin/python3
"""Real GTK Wi-Fi dialog: compact layout, filtering, absence and clean closure."""
from pathlib import Path
import os,sys,time,json
assert os.getuid()!=0 and Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
import gi
gi.require_version('Gtk','4.0');gi.require_version('Adw','1')
from gi.repository import Gtk,Adw,GLib
sys.path.insert(0,'/usr/share/saffroncore/native')
from wifi_settings import WifiDialog
Adw.init()
mode=sys.argv[1];assert mode in ('present','absent')
record=Path(sys.argv[2]);assert not record.exists()
window=Adw.Window(title='Native Wi-Fi layout test',default_width=560,default_height=420)
window.set_content(Gtk.Box())
dialog=WifiDialog(lambda:None);dialog.present(window);window.present()
model=dialog.wifi
def wait(predicate,seconds=20):
 deadline=time.monotonic()+seconds
 while time.monotonic()<deadline:
  while GLib.MainContext.default().pending():GLib.MainContext.default().iteration(False)
  if predicate():return
  time.sleep(.01)
 raise AssertionError('Wi-Fi layout did not reach the expected state')
try:
 wait(lambda:model.available and not model.loading and dialog.get_width()>0)
 if mode=='present':
  wait(lambda:len(dialog.rows)==4 and not model.operation)
  dialog.search.set_text('no-such-network-qa')
  wait(lambda:dialog.empty.get_visible() and dialog.empty.get_title()=='No matching networks')
  assert not any(w['row'].get_visible() for w in dialog.rows.values())
  dialog.search.set_text('Enhanced Open')
  wait(lambda:sum(w['row'].get_visible() for w in dialog.rows.values())==1)
  assert not dialog.empty.get_visible()
  dialog.search.set_text('')
  wait(lambda:all(w['row'].get_visible() for w in dialog.rows.values()))
 else:
  wait(lambda:dialog.status.get_title()=='No Wi-Fi adapter detected')
  assert not model.devices and not dialog.rows
  assert not dialog.enabled.get_sensitive() and not dialog.scan.get_sensitive()
 assert dialog.get_width()<=window.get_width() and dialog.get_height()<=window.get_height()
 record.write_text(json.dumps({'status':'ready','mode':mode,'window':[window.get_width(),window.get_height()],
                              'dialog':[dialog.get_width(),dialog.get_height()]}))
 deadline=time.monotonic()+3
 wait(lambda:time.monotonic()>=deadline,5)
 print('PASS: real compact Wi-Fi dialog '+mode+' state, filtering/controls and constrained layout')
finally:
 dialog.close();dialog.cleanup();window.close()
 assert not model.handlers and not model.watched and not model.timer and not model.agent_watch
