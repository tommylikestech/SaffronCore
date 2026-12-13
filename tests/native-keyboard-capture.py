#!/usr/bin/python3
"""Temporary real Wayland client for held-key QA in a disposable VM.

Only counts text in its own synthetic test entry. No global key capture.
"""
import json,os,sys,time
from pathlib import Path
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert os.getuid()!=0
import gi
gi.require_version('Gtk','4.0')
from gi.repository import Gtk,GLib
record=Path(sys.argv[1])
assert record.parent==Path(os.environ['XDG_RUNTIME_DIR']) and not record.exists()
app=Gtk.Application(application_id='org.saffroncore.KeyboardQA')
window=None
entry=None
started=time.monotonic()
def save(phase):
    value=entry.get_text()
    assert len(value)<512 and set(value)<=set('a'),'Expected synthetic fixture only'
    record.write_text(json.dumps({'phase':phase,'count':len(value),
        'active':window.is_active(),'seconds':time.monotonic()-started}))
    record.chmod(0o600)
def activated(application):
    global window,entry
    window=Gtk.ApplicationWindow(application=application,title='Disposable typing check',
        default_width=360,default_height=140)
    entry=Gtk.Entry(placeholder_text='Synthetic held-key test')
    window.set_child(entry)
    window.connect('notify::is-active',lambda *_:save('ready' if window.is_active() else 'waiting'))
    entry.connect('changed',lambda *_:save('typing'))
    window.present()
    entry.grab_focus()
    def finish():
        save('complete');application.quit();return False
    GLib.timeout_add(5000,finish)
app.connect('activate',activated)
app.run([])
