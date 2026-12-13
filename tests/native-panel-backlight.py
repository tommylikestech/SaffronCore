#!/usr/bin/python3
"""Exercise the shipped Home, Control Center and Shell against a QEMU ACPI panel.

Boot a disposable Q35 guest with qemu-battery.asl and qemu-panel.asl compiled
as test SSDTs, Virtio VGA at 00:01.0 and acpi_backlight=video for this boot.
Run as the signed-in desktop user. Never write sysfs nodes from the test.
"""
import os
from pathlib import Path
import sys
import time

assert os.getuid() != 0
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
assert Path('/sys/class/power_supply/QBAT/model_name').read_text().strip() == 'QEMU QA Battery'
panel = Path('/sys/class/backlight/acpi_video0')
assert int((panel / 'max_brightness').read_text()) == 20
original = int((panel / 'actual_brightness').read_text())
assert 0 < original <= 20

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gio, GLib
sys.path.insert(0, '/usr/share/saffroncore/native')
from control_center import ControlCenter
from power_settings import PowerDialog

Adw.init()
settings = Gio.Settings.new('org.gnome.desktop.interface')
home = PowerDialog(lambda: None)
center = ControlCenter(home.services, lambda: None, lambda: None, lambda: None, settings)
widgets = [home.brightness, center.brightness]
session = Gio.bus_get_sync(Gio.BusType.SESSION, None)


def verify(expected):
    context = GLib.MainContext.default()
    deadline = time.monotonic() + 6
    while time.monotonic() < deadline:
        context.iteration(False)
        actual = int((panel / 'actual_brightness').read_text())
        if actual == expected and all(not w.busy and w.request is None for w in widgets):
            for widget in widgets:
                widget.refresh()
                assert widget.get_visible()
                assert widget.percent.get_text() == f'{expected * 5}%'
                assert not widget.scale.has_css_class('error')
            return
        time.sleep(0.01)
    raise AssertionError(f'Expected {expected}/20, saw {actual}/20')


try:
    verify(original)
    for value in (30, 45, 70):
        home.brightness.scale.set_value(value)
    verify(14)
    center.brightness.scale.set_value(50)
    verify(10)
    for method, expected in [('BrightnessUp', 11), ('BrightnessDown', 10)]:
        session.call_sync('org.saffroncore.Shell', '/org/saffroncore/Shell',
                          'org.saffroncore.Shell', method, None, None,
                          Gio.DBusCallFlags.NONE, 3000, None)
        verify(expected)
finally:
    try:
        home.brightness.refresh()
        home.brightness.scale.set_value(original * 5)
        verify(original)
    finally:
        center.close()
        home.cleanup()
print('PASS Home, Control Center and Shell agree with ACPI panel readback and restore the original level')
