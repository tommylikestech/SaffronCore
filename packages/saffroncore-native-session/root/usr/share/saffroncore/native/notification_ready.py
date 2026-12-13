"""Bounded startup readiness for the session-owned notification daemon.

Debian's mako.service already reserves the notification BusName in systemd.
Use Type=exec with this short-lived control process instead of registering a
second Type=dbus unit with the same name. GPL-3.0-or-later, SaffronCore 2026.
"""
import os
import sys
from gi.repository import Gio, GLib


def main():
    expected = os.environ.get('MAINPID', '')
    if not expected.isdecimal() or int(expected) <= 1:
        print('Notification readiness needs the service main process.', file=sys.stderr)
        return 1
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    loop = GLib.MainLoop()
    ready = False

    def appeared(_bus, _name, owner):
        nonlocal ready
        try:
            reply = bus.call_sync('org.freedesktop.DBus', '/org/freedesktop/DBus',
                'org.freedesktop.DBus', 'GetConnectionUnixProcessID',
                GLib.Variant('(s)', (owner,)), GLib.VariantType.new('(u)'),
                Gio.DBusCallFlags.NONE, 1500, None)
            ready = reply.unpack()[0] == int(expected)
        except GLib.Error:
            ready = False
        loop.quit()

    def expired():
        nonlocal timer
        timer = 0
        loop.quit()
        return False

    watch = Gio.bus_watch_name_on_connection(bus, 'org.freedesktop.Notifications',
        Gio.BusNameWatcherFlags.NONE, appeared, lambda *_: None)
    timer = GLib.timeout_add_seconds(5, expired)
    try:
        loop.run()
    finally:
        Gio.bus_unwatch_name(watch)
        if timer:
            GLib.source_remove(timer)
    if not ready:
        print('The native notification daemon did not acquire its service name.', file=sys.stderr)
    return 0 if ready else 1


if __name__ == '__main__':
    sys.exit(main())
