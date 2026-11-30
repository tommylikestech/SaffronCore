#!/bin/bash
# Disposable VM integration; round-trip actual installed GSettings and shell actors.
set -euo pipefail
test_user=${1:-pilot}
test_uid=$(id -u "$test_user")
runuser -u "$test_user" -- env DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$test_uid/bus" python3 - <<'PY'
import json, time
from gi.repository import Gio,GLib
s=Gio.Settings.new('org.gnome.shell.extensions.saffroncore')
bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
def read():
 return json.loads(bus.call_sync('org.gnome.Shell','/org/saffroncore/TestProbe','org.saffroncore.TestProbe','Read',None,GLib.VariantType('(s)'),Gio.DBusCallFlags.NONE,3000,None).unpack()[0])
def settle():
 Gio.Settings.sync();time.sleep(.6)
old={key:s.get_value(key) for key in ['show-desktop-cards','show-clock-widget','show-calendar-widget','show-focus-widget','show-productivity-bar','productivity-auto-hide','productivity-position','taskbar-icon-size','taskbar-alignment','taskbar-translucent']}
try:
 s.set_boolean('show-desktop-cards',True)
 s.set_boolean('show-clock-widget',False);s.set_boolean('show-calendar-widget',True);s.set_boolean('show-focus-widget',False);settle()
 state=read();assert not state['clock'] and state['calendar'] and not state['focus'],state
 s.set_boolean('show-calendar-widget',False);settle();assert not read()['cards']
 s.set_boolean('show-clock-widget',True);settle();assert read()['clock']
 s.set_int('taskbar-icon-size',24);s.set_string('taskbar-alignment','left');s.set_boolean('taskbar-translucent',False);settle()
 small=read();assert small['panelHeight']==45 and small['shelfParent']=='left',small
 s.set_int('taskbar-icon-size',40);s.set_string('taskbar-alignment','center');settle()
 large=read();assert large['panelHeight']==61 and large['shelfParent']=='center',large
 s.set_boolean('productivity-auto-hide',False);s.set_string('productivity-position','left');settle()
 left=read();assert left['bar'] and left['barWidth']<=360 and left['barHeight']<55,left
 s.set_string('productivity-position','right');settle();assert read()['barX']>left['barX']
 s.set_boolean('show-productivity-bar',False);settle();assert not read()['bar'] and not read()['edge']
 assert read()['workTop']==read()['monitorTop'],'Hidden bar reserves a top strip'
 print('PASS: independent widgets, all-widgets-hidden state, taskbar sizes/alignment, compact bar positions and disabled reveal edge')
finally:
 for key,value in old.items():s.set_value(key,value)
 settle()
PY
