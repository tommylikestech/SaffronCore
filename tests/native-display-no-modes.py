#!/usr/bin/python3
"""A real disabled virtual output with no advertised modes remains understandable."""
from pathlib import Path
import os,sys,tempfile,time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert os.getuid()!=0
temporary=tempfile.TemporaryDirectory(prefix='native-display-no-modes-')
os.environ['XDG_CONFIG_HOME']=temporary.name
sys.path.insert(0,'/usr/share/saffroncore/native')
import gi
gi.require_version('Gtk','4.0');gi.require_version('Adw','1')
from gi.repository import Adw,GLib
import displays
from ipc import request
from display_settings import DisplayDialog
app=Adw.Application(application_id='org.saffroncore.NoDisplayModesQA');app.register(None)
window=Adw.ApplicationWindow(application=app,default_width=1000,default_height=720);window.present()
original=displays.snapshot();assert len(original)==1
dialog=None;ident=None;before=None
def drain():
    while GLib.MainContext.default().pending():GLib.MainContext.default().iteration(False)
def wait(predicate,seconds=12):
    deadline=time.monotonic()+seconds
    while not predicate() and time.monotonic()<deadline:
        drain();time.sleep(.01)
    assert predicate(),'Display dialog did not reach expected state'
try:
    ident=request('wayfire/create-headless-output',{'width':1024,'height':768})['output']['id']
    before=displays.snapshot();headless=next(row['name'] for row in before if row['name'].startswith('HEADLESS'))
    dialog=DisplayDialog();dialog.present(window)
    wait(lambda:not dialog.pending and len(dialog.outputs)==2)
    dialog.device.set_selected(next(i for i,row in enumerate(dialog.outputs) if row['name']==headless));drain()
    dialog.enabled.set_active(False);drain();assert dialog.apply_button.get_sensitive()
    dialog.apply_button.emit('clicked');wait(lambda:dialog.confirmation is not None)
    dialog.confirmation.emit('response','keep')
    wait(lambda:not dialog.pending and dialog.confirmation is None)
    assert not dialog.row()['enabled'] and dialog.row()['mode'] is None
    assert not dialog.enabled.get_sensitive() and not dialog.mode.get_sensitive()
    assert not dialog.arrangement.get_sensitive() and not dialog.apply_button.get_sensitive()
    assert 'not reporting' in dialog.status.get_text(),dialog.status.get_text()
    print('PASS: actual disabled virtual output with no modes shows an explanation and disables unavailable controls',flush=True)
finally:
    if dialog:dialog.cleanup()
    if before is not None:
        # QA-only restoration uses the exact mode observed before disabling this
        # virtual output. The product does not accept arbitrary timing strings.
        displays.apply(displays.layout(before));time.sleep(.4)
        rows=request('window-rules/list-views')
        current=next((v['output-id'] for v in rows if v.get('output-name')==headless),None)
        if current is not None:
            try:request('wayfire/destroy-headless-output',{'output-id':current})
            except RuntimeError as error:
                if 'not a headless output created from an IPC command' not in str(error):raise
                # Wayfire 0.9 assigns a new logical ID on re-enable, but its
                # testing-only destroy method still tracks the old ID. The outer
                # disposable VM runner logs out/in to retire this backend.
                print('QA cleanup: native session restart required for the re-enabled virtual backend',flush=True)
    elif ident is not None:request('wayfire/destroy-headless-output',{'output-id':ident})
    displays.rollback(original)
    window.close();app.quit();temporary.cleanup()
