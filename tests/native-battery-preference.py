#!/usr/bin/python3
"""Known-state widget regression; this does not simulate a physical battery."""
from pathlib import Path
import sys,gi
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
gi.require_version('Gtk','4.0')
sys.path.insert(0,'/usr/share/saffroncore/native')
from gi.repository import Gio,Gtk
from services import Services,battery_state
from control_center import ControlCenter
Gtk.init()
interface=Gio.Settings.new('org.gnome.desktop.interface')
original=interface.get_user_value('show-battery-percentage')
services=Services(lambda:None,network=False,audio=False)
control=ControlCenter(services,lambda:None,lambda:None,lambda:None,interface)
try:
    for present,show,visible in ((True,True,True),(True,False,False),(False,True,False)):
        services.battery_data=battery_state(present,55,2,3600)
        interface.set_boolean('show-battery-percentage',show)
        control.update()
        assert control.percent.get_visible()==visible,(present,show,visible)
        assert control.battery_icon.get_visible()==present
        assert ('Battery not detected' not in control.button.get_tooltip_text())
        if visible:assert control.percent.get_label()=='55%'
    services.battery_data=battery_state(False,None,0,0,available=False)
    control.update()
    assert control.battery_icon.get_visible() and not control.percent.get_visible()
    assert 'Battery information unavailable' in control.button.get_tooltip_text()
    print('PASS: known-state Shelf hides battery icon/percentage for confirmed absence, respects laptop percentage preference and retains unavailable-service status. Physical battery validation is separate.')
finally:
    control.close();services.close()
    if original is None:interface.reset('show-battery-percentage')
    else:interface.set_value('show-battery-percentage',original)
    Gio.Settings.sync()
