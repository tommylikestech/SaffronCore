#!/bin/bash
set -euo pipefail
test "$(cat /sys/class/dmi/id/sys_vendor)" = QEMU
runuser -u pilot -- env DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus python3 - <<'PY'
import json,time
from gi.repository import Gio, GLib
bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
s=Gio.Settings.new('org.gnome.shell.extensions.saffroncore')
interface=Gio.Settings.new('org.gnome.desktop.interface')
original={key:s.get_value(key) for key in ('show-productivity-bar','productivity-auto-hide','focus-until')}
animations=interface.get_boolean('enable-animations')
def read():
 return json.loads(bus.call_sync('org.gnome.Shell','/org/saffroncore/TestProbe','org.saffroncore.TestProbe','Read',None,GLib.VariantType('(s)'),Gio.DBusCallFlags.NONE,3000,None).unpack()[0])
def settle(delay=.4):
 Gio.Settings.sync();time.sleep(delay)
try:
 s.set_boolean('show-productivity-bar',True);s.set_boolean('productivity-auto-hide',False)
 s.set_int64('focus-until',int(time.time())+60);settle()
 a=read();settle(1.5);b=read()
 assert a['barHeadingId']==b['barHeadingId'] and a['barDetail']!=b['barDetail'],(a,b)
 assert b['barOpacity']==255 and not b['barTransition'],b
 print('PASS: Focus ticks update existing labels; reveal animation settles at full opacity')
 interface.set_boolean('enable-animations',False);settle()
 for i in range(5):
  s.set_boolean('show-productivity-bar',False);settle(.1);assert not read()['bar']
  s.set_boolean('show-productivity-bar',True);settle(.1)
  state=read();assert state['bar'] and state['barOpacity']==255 and not state['barTransition'],state
 print('PASS: reduced motion switches visibility immediately; repeated reveal/hide stays consistent')
finally:
 for key,value in original.items():s.set_value(key,value)
 interface.set_boolean('enable-animations',animations);settle()
PY
