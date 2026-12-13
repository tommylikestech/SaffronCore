#!/usr/bin/python3
"""Inspect the real native notification service without altering enablement."""
import json, os, subprocess
from pathlib import Path
from gi.repository import Gio, GLib
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
assert os.getuid() != 0

def state(name):
    result = subprocess.check_output(['systemctl','--user','show',name,
        '-p','ActiveState','-p','MainPID','-p','Result','-p','UnitFileState'], text=True)
    return dict(line.split('=',1) for line in result.splitlines())

unit = 'saffroncore-native-notifications.service'
native = state(unit)
assert native['ActiveState'] == 'active', native
pid = int(native['MainPID'])
assert pid > 1
actual = subprocess.check_output(['pgrep','-u',str(os.getuid()),'-x','mako'],text=True).split()
assert actual == [str(pid)], actual
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
owner = bus.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus',
    'GetConnectionUnixProcessID',GLib.Variant('(s)',('org.freedesktop.Notifications',)),
    GLib.VariantType.new('(u)'),Gio.DBusCallFlags.NONE,1500,None).unpack()[0]
assert owner == pid, (owner,pid)
assert state('mako.service')['ActiveState'] == 'inactive', state('mako.service')
for target in ('saffroncore-native-session.target','graphical-session.target'):
    assert state(target)['ActiveState'] == 'active', (target,state(target))
subprocess.run(['systemctl','--user','reload',unit], check=True)
assert state(unit)['MainPID'] == str(pid), state(unit)
assert state(unit)['ActiveState'] == 'active', state(unit)
print(json.dumps({'native':native,'debian':state('mako.service'),'notification_owner':owner,
    'status':'PASS: one daemon, correct bus owner, required session service active, Debian unit inactive and ordinary reload retains PID'},indent=2))
