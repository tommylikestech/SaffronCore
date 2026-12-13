#!/usr/bin/python3
"""Read only the synthetic text entered in this disposable QA window."""
import json,os,sys,time
from pathlib import Path
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert os.getuid()!=0
import gi
gi.require_version('Gtk','4.0')
from gi.repository import Gtk,GLib
record=Path(sys.argv[1])
assert record.parent==Path(os.environ['XDG_RUNTIME_DIR']) and not record.exists()
app=Gtk.Application(application_id='org.saffroncore.LayoutQA')
def activated(application):
 window=Gtk.ApplicationWindow(application=application,title='Disposable layout check',
  default_width=360,default_height=140)
 entry=Gtk.Entry(placeholder_text='Synthetic layout test')
 window.set_child(entry)
 def save(*_):
  value=entry.get_text()
  assert len(value)<8 and set(value)<=set("yzéèe'"),'Expected synthetic fixture only'
  record.write_text(json.dumps({'text':value,'active':window.is_active()},ensure_ascii=False))
  record.chmod(0o600)
 window.connect('notify::is-active',save)
 entry.connect('changed',save)
 window.present();entry.grab_focus()
 GLib.timeout_add(8000,lambda:(application.quit(),False)[1])
app.connect('activate',activated)
app.run([])
