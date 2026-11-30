#!/usr/bin/python3
"""Read-only check after login/overview, with the disposable VM probe enabled."""
import json
from gi.repository import Gio, GLib

s = Gio.Settings.new('org.gnome.shell.extensions.saffroncore')
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
state = json.loads(bus.call_sync('org.gnome.Shell', '/org/saffroncore/TestProbe',
    'org.saffroncore.TestProbe', 'Read', None, GLib.VariantType('(s)'),
    Gio.DBusCallFlags.NONE, 3000, None).unpack()[0])
if not s.get_boolean('show-desktop-cards'):
    assert not state['cards'], state
if not s.get_boolean('show-productivity-bar'):
    assert not state['bar'] and not state['edge'], state
if state['overview']:
    assert not state['bar'] and not state['edge'] and not state['cards'], state
assert not state['dash'] and state['dashHeight'] == 0, state
assert state['shelfMapped'], state
assert state['workTop'] == state['monitorTop'], state
print('PASS: saved visibility survives login/overview; one shelf and no reserved top strip')
