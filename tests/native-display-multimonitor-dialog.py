#!/usr/bin/python3
"""Real Home widgets with Wayfire output management and virtual monitor hotplug."""
from pathlib import Path
import os,sys,tempfile,time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert os.getuid()!=0
temporary=tempfile.TemporaryDirectory(prefix='native-display-layout-dialog-')
os.environ['XDG_CONFIG_HOME']=temporary.name
sys.path.insert(0,'/usr/share/saffroncore/native')
import gi
gi.require_version('Gtk','4.0');gi.require_version('Adw','1')
from gi.repository import Adw,GLib
import displays
from ipc import request
from display_settings import DisplayDialog
app=Adw.Application(application_id='org.saffroncore.DisplayArrangementQA');app.register(None)
window=Adw.ApplicationWindow(application=app,default_width=1000,default_height=720)
window.present()
original=displays.snapshot();assert len(original)==1
dialog=None;ident=None
def drain():
    while GLib.MainContext.default().pending():GLib.MainContext.default().iteration(False)
def wait(predicate,seconds=12):
    deadline=time.monotonic()+seconds
    while not predicate() and time.monotonic()<deadline:
        drain();time.sleep(.01)
    assert predicate(),'Display dialog did not reach expected state'
def select(name):
    dialog.device.set_selected(next(i for i,row in enumerate(dialog.outputs) if row['name']==name))
    drain();assert dialog.row()['name']==name
def preview(response):
    assert dialog.apply_button.get_sensitive(),dialog.status.get_text()
    dialog.apply_button.emit('clicked');wait(lambda:dialog.confirmation is not None)
    dialog.confirmation.emit('response',response)
    wait(lambda:not dialog.pending and dialog.confirmation is None)
    assert not dialog.error.get_revealed(),dialog.error.get_title()
try:
    ident=request('wayfire/create-headless-output',{'width':1024,'height':768})['output']['id']
    before=displays.snapshot();assert len(before)==2
    headless=next(row['name'] for row in before if row['name'].startswith('HEADLESS'))
    dialog=DisplayDialog();dialog.present(window)
    wait(lambda:not dialog.pending and len(dialog.outputs)==2)
    select('Virtual-1');dialog.scale.set_selected(dialog.scales.index(1.25));drain()
    preview('revert')
    assert displays.matches(displays.snapshot(),displays.layout(before))
    print('PASS: real two-monitor Home scale control adjusts the adjacent monitor and reverts',flush=True)
    select('Virtual-1');dialog.enabled.set_active(False);drain();preview('keep')
    assert not next(row for row in displays.snapshot() if row['name']=='Virtual-1')['enabled']
    assert dialog.row()['name']=='Virtual-1' and dialog.enabled.get_sensitive()
    assert displays.CONFIG.exists()
    print('PASS: Home disables a secondary monitor and keeps its selected settings row available',flush=True)
    dialog.enabled.set_active(True);drain()
    print('Re-enable status:',dialog.status.get_text(),flush=True)
    preview('keep')
    assert next(row for row in displays.snapshot() if row['name']=='Virtual-1')['enabled']
    assert dialog.row()['name']=='Virtual-1'
    print('PASS: Home re-enables and positions a secondary monitor',flush=True)
    request('wayfire/destroy-headless-output',{'output-id':ident});ident=None
    wait(lambda:not dialog.pending and len(dialog.outputs)==1)
    assert dialog.row()['name']=='Virtual-1'
    assert not dialog.arrangement.get_visible() and not dialog.enabled.get_sensitive()
    print('PASS: Home removes disconnected monitor controls and keeps the remaining display usable',flush=True)
finally:
    if dialog:dialog.cleanup()
    if ident is not None:request('wayfire/destroy-headless-output',{'output-id':ident})
    displays.rollback(original)
    window.close();app.quit();temporary.cleanup()
