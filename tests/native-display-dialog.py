#!/usr/bin/python3
"""Real GTK controls and compositor, using a temporary per-user settings location."""
from pathlib import Path
import os,sys,tempfile,time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert os.getuid()!=0
temporary=tempfile.TemporaryDirectory(prefix='native-display-dialog-')
os.environ['XDG_CONFIG_HOME']=temporary.name
sys.path.insert(0,'/usr/share/saffroncore/native')
import gi
gi.require_version('Gtk','4.0');gi.require_version('Adw','1')
from gi.repository import Adw,GLib
import displays
from display_settings import DisplayDialog
app=Adw.Application(application_id='org.saffroncore.DisplayDialogQA')
app.register(None)
window=Adw.ApplicationWindow(application=app,default_width=900,default_height=720)
window.present()
before=displays.snapshot()
dialog=None
def drain():
    while GLib.MainContext.default().pending():GLib.MainContext.default().iteration(False)
def wait(predicate,seconds=12):
    deadline=time.monotonic()+seconds
    while not predicate() and time.monotonic()<deadline:
        drain();time.sleep(.01)
    assert predicate(),'Display dialog did not reach expected state'
try:
    dialog=DisplayDialog();dialog.present(window)
    wait(lambda:not dialog.pending and bool(dialog.outputs))
    assert not dialog.apply_button.get_sensitive()
    assert not dialog.enabled.get_sensitive(),'Cannot disable the last display'
    assert not displays.CONFIG.exists()
    dialog.scale.set_selected(dialog.scales.index(1.25));drain()
    assert dialog.apply_button.get_sensitive()
    dialog.apply_button.emit('clicked')
    wait(lambda:dialog.confirmation is not None)
    assert dialog.pending and not dialog.apply_button.get_sensitive()
    assert displays.snapshot()[0]['scale']==1.25
    dialog.confirmation.emit('response','revert')
    wait(lambda:not dialog.pending and dialog.confirmation is None)
    assert displays.matches(displays.snapshot(),displays.layout(before))
    assert not displays.CONFIG.exists()
    print('PASS: real Home display widgets apply a scale preview and the visible confirmation reverts it',flush=True)
    dialog.scale.set_selected(dialog.scales.index(1.25));drain()
    dialog.apply_button.emit('clicked');wait(lambda:dialog.confirmation is not None)
    process=dialog.process
    dialog.close();drain();dialog.cleanup()
    wait(lambda:process.poll() is not None)
    assert displays.matches(displays.snapshot(),displays.layout(before))
    assert not displays.CONFIG.exists()
    assert not dialog.monitor_connections and not dialog.refresh_timer and not dialog.countdown
    print('PASS: closing the settings dialog reverts the active preview and clears its monitors/timers',flush=True)
finally:
    if dialog:dialog.cleanup()
    displays.rollback(before)
    window.close();app.quit();temporary.cleanup()
