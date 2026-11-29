#!/usr/bin/python3
"""Example SaffronCore Productivity Bar integration. Requires python3-gi."""
from gi.repository import Gio, GLib

bus = Gio.bus_get_sync(Gio.BusType.SESSION)
loop = GLib.MainLoop()
progress = 0.0
paused = False
destination = 'org.saffroncore.Productivity'
path = '/org/saffroncore/Productivity'
interface = 'org.saffroncore.Productivity1'

def publish():
    global progress
    if not paused:
        progress = min(1.0, progress + .02)
    payload = GLib.Variant('(ssssda{ss})', ('example', 'Example project', 'Paused' if paused else 'Demonstration progress',
        'folder-symbolic', progress, {'pause': 'Resume' if paused else 'Pause', 'close': 'Dismiss'}))
    try:
        bus.call_sync(destination, path, interface, 'Publish', payload, None, Gio.DBusCallFlags.NONE, 2000, None)
    except GLib.Error as error:
        print(error.message)
        loop.quit()
        return GLib.SOURCE_REMOVE
    return GLib.SOURCE_CONTINUE

def action(_bus, _sender, _path, _interface, _signal, parameters):
    global paused
    identifier, name = parameters.unpack()
    if identifier != 'example':
        return
    if name == 'pause':
        paused = not paused
    elif name == 'close':
        loop.quit()

bus.signal_subscribe(destination, interface, 'ActionInvoked', path, None, Gio.DBusSignalFlags.NONE, action)
publish()
GLib.timeout_add_seconds(1, publish)
try:
    loop.run()
except KeyboardInterrupt:
    pass
finally:
    try:
        bus.call_sync(destination, path, interface, 'Withdraw', GLib.Variant('(s)', ('example',)), None, Gio.DBusCallFlags.NONE, 2000, None)
    except GLib.Error:
        pass
