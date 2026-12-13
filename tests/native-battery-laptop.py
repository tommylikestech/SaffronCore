#!/usr/bin/python3
"""Real kernel/UPower data from the explicitly booted QEMU battery fixture."""
from pathlib import Path
import os,sys,time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert os.getuid()!=0
assert any((path/'model_name').is_file() and (path/'model_name').read_text().strip()=='QEMU QA Battery'
           for path in Path('/sys/class/power_supply').iterdir()),'Boot the explicit QA-only ACPI battery fixture'
import gi
gi.require_version('Gtk','4.0');gi.require_version('Adw','1')
from gi.repository import Adw,Gio,GLib
sys.path.insert(0,'/usr/share/saffroncore/native')
from power_settings import PowerDialog
from control_center import ControlCenter
Adw.init()
interface=Gio.Settings.new('org.gnome.desktop.interface')
original=interface.get_user_value('show-battery-percentage')
dialog=PowerDialog(lambda:None)
control=ControlCenter(dialog.services,lambda:None,lambda:None,lambda:None,interface)
def drain():
    while GLib.MainContext.default().pending():GLib.MainContext.default().iteration(False)
try:
    deadline=time.monotonic()+8
    while not dialog.services.battery_data['available'] and time.monotonic()<deadline:
        drain();time.sleep(.01)
    data=dialog.services.battery_data
    assert data['available'] and data['present'] and data['label']=='55%',data
    assert 'On battery' in data['detail'],data
    for percentage in (False,True,False):
        interface.set_boolean('show-battery-percentage',percentage);drain()
        dialog.render();control.update()
        assert control.battery_icon.get_visible() and dialog.icon.get_visible()
        assert dialog.percentage.get_visible() and dialog.level.get_visible()
        assert dialog.level.get_value()==55
        assert control.percent.get_visible()==percentage
        assert dialog.percentage.get_active()==percentage
        if percentage:assert control.percent.get_label()=='55%'
    print('PASS: real kernel ACPI battery → UPower → Shelf/Home widgets report 55%; the battery icon stays visible with percentage off or on, and Home retains its battery controls')
finally:
    control.close();dialog.cleanup()
    if original is None:interface.reset('show-battery-percentage')
    else:interface.set_value('show-battery-percentage',original)
    drain()
    assert interface.get_user_value('show-battery-percentage')==original
