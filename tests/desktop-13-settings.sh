#!/bin/bash
# Disposable VM only: real settings, actors and the configurable timer.
set -euo pipefail
test_user=${1:-pilot}
test_uid=$(id -u "$test_user")
runuser -u "$test_user" -- env DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$test_uid/bus" python3 - <<'PY'
import json,time,subprocess
from gi.repository import Gio,GLib
s=Gio.Settings.new('org.gnome.shell.extensions.saffroncore')
bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
def read():
 return json.loads(bus.call_sync('org.gnome.Shell','/org/saffroncore/TestProbe','org.saffroncore.TestProbe','Read',None,GLib.VariantType('(s)'),Gio.DBusCallFlags.NONE,3000,None).unpack()[0])
def settle():
 Gio.Settings.sync();time.sleep(.5)
 while GLib.MainContext.default().pending():GLib.MainContext.default().iteration(False)
old={key:s.get_value(key) for key in ['menu-effects','show-desktop-cards','widget-position','focus-duration']}
try:
 assert read()['quickHeader'] and read()['calendarHeader'],read()
 s.set_boolean('menu-effects',False);settle();assert not read()['menuGlass']
 s.set_boolean('menu-effects',True);settle();assert read()['menuGlass']
 s.set_boolean('show-desktop-cards',True);s.set_string('widget-position','left');settle();left=read()['cardsX']
 s.set_string('widget-position','right');settle();assert read()['cardsX']>left,read()
 s.set_int64('focus-until',0);s.set_int('focus-duration',5);settle()
 bus.call_sync('org.gnome.Shell','/org/saffroncore/Shell','org.saffroncore.Shell','ToggleFocus',None,None,Gio.DBusCallFlags.NONE,3000,None)
 settle();remaining=int(subprocess.check_output(['gsettings','get','org.gnome.shell.extensions.saffroncore','focus-until'],text=True).split()[-1])-time.time()
 assert 290 < remaining <= 300,remaining
 bus.call_sync('org.gnome.Shell','/org/saffroncore/Shell','org.saffroncore.Shell','ToggleFocus',None,None,Gio.DBusCallFlags.NONE,3000,None)
 print('PASS: control-center/calendar headers, effect switch, widget position and configurable Focus duration')
finally:
 s.set_int64('focus-until',0)
 for key,value in old.items():s.set_value(key,value)
 settle()
PY
