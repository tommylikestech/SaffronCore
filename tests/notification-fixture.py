#!/usr/bin/python3
"""Notification action fixture; only installed in disposable QA guests."""
import json
from pathlib import Path
from gi.repository import Gio, GLib

assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
events, ids = [], []
name = 'org.saffroncore.NotificationFixture'
xml = '''<node><interface name="org.saffroncore.NotificationFixture">
<method name="Send"><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="y" direction="in"/><arg type="u" direction="in"/><arg type="u" direction="out"/></method>
<method name="Read"><arg type="s" direction="out"/></method>
<method name="Clear"/></interface></node>'''

def notify(method, args, result=None):
    return bus.call_sync('org.freedesktop.Notifications', '/org/freedesktop/Notifications',
        'org.freedesktop.Notifications', method, args, result, Gio.DBusCallFlags.NONE, 3000, None)

def call(_bus, _sender, _path, _interface, method, args, invocation):
    try:
        if method == 'Send':
            title, body, urgency, replace = args.unpack()
            result = notify('Notify', GLib.Variant('(susssasa{sv}i)',
                ('SaffronCore QA', replace, 'saffroncore', title, body,
                 ['default', 'Open', 'done', 'Mark done'], {'urgency': GLib.Variant('y', urgency)}, -1)), GLib.VariantType('(u)'))
            ids.append(result.unpack()[0]);invocation.return_value(result)
        elif method == 'Read':
            invocation.return_value(GLib.Variant('(s)', (json.dumps(events),)))
        elif method == 'Clear':
            for value in set(ids):notify('CloseNotification', GLib.Variant('(u)', (value,)))
            ids.clear();events.clear();invocation.return_value(None)
    except Exception as error:
        invocation.return_dbus_error(name+'.Failed', str(error))

def signal(_bus, _sender, _path, _interface, method, args):
    events.append({'signal': method, 'arguments': args.unpack()})

bus.register_object('/org/saffroncore/NotificationFixture', Gio.DBusNodeInfo.new_for_xml(xml).interfaces[0], call, None, None)
bus.signal_subscribe('org.freedesktop.Notifications', 'org.freedesktop.Notifications', None,
    '/org/freedesktop/Notifications', None, Gio.DBusSignalFlags.NONE, signal)
Gio.bus_own_name_on_connection(bus, name, Gio.BusNameOwnerFlags.NONE, None, None)
GLib.MainLoop().run()
