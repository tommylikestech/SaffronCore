#!/usr/bin/python3
"""Real GTK dialog preserves saved typing values and follows external changes.

Use only in a disposable VM. Actual held-key behavior is a separate UI check.
"""
import os,sys
from pathlib import Path
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert os.getuid()!=0
import gi
gi.require_version('Gtk','4.0')
gi.require_version('Adw','1')
from gi.repository import Adw,Gio,GLib,Gtk
sys.path.insert(0,'/usr/share/saffroncore/native')
from keyboard_settings import KeyboardDialog
Adw.init()
settings=Gio.Settings.new('org.gnome.desktop.peripherals.keyboard')
keys=('repeat','delay','repeat-interval')
saved={key:settings.get_user_value(key) for key in keys}
dialog=None
def drain():
    context=GLib.MainContext.default()
    while context.pending():context.iteration(False)
try:
    settings.set_boolean('repeat',True)
    settings.set_uint('delay',4000)
    settings.set_uint('repeat-interval',1250)
    Gio.Settings.sync();drain()
    dialog=KeyboardDialog()
    assert settings.get_uint('delay')==4000 and dialog.delay.get_value()==4000
    assert settings.get_uint('repeat-interval')==1250 and dialog.interval.get_value()==1250
    settings.set_uint('delay',250)
    settings.set_uint('repeat-interval',40)
    settings.set_boolean('repeat',False)
    Gio.Settings.sync();drain()
    assert dialog.delay.get_value()==250 and dialog.interval.get_value()==40
    assert not dialog.delay.get_sensitive() and not dialog.interval.get_sensitive()
    assert not dialog.repeat.get_active()
    dialog.test_entry.set_text('Synthetic QA typing')
    dialog.cleanup()
    assert not dialog.handlers and dialog.test_entry.get_text()==''
    # Closed views must not retain live preference handlers or entry text.
    settings.set_uint('delay',600);Gio.Settings.sync();drain()
    assert dialog.delay.get_value()==250
    print('PASS: real GTK dialog preserves unusual saved values, follows external changes, disables repeat controls and clears handlers/test text on close')
finally:
    if dialog:dialog.cleanup()
    for key,value in saved.items():
        if value is None:settings.reset(key)
        else:settings.set_value(key,value)
    Gio.Settings.sync();drain()
    assert {key:settings.get_user_value(key) for key in keys}==saved
