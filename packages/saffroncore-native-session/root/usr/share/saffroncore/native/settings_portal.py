#!/usr/bin/python3
"""Add the native desktop's accent to the established settings portal.

SaffronCore Project, 2026. GPL-3.0-or-later.
No GTK import, polling, settings writes, credentials or general-purpose proxy.
The frontend merges this backend with GTK; all other settings remain there.
"""
import signal
from gi.repository import Gio, GLib

NAME = 'org.freedesktop.impl.portal.desktop.saffroncore'
PATH = '/org/freedesktop/portal/desktop'
INTERFACE = 'org.freedesktop.impl.portal.Settings'
APPEARANCE = 'org.freedesktop.appearance'
KEY = 'accent-color'
# Public AdwAccentColor API values, not a copied theme or a forced application
# palette: https://gnome.pages.gitlab.gnome.org/libadwaita/doc/1.7/enum.AccentColor.html
COLORS = {
    'blue': 0x3584E4, 'teal': 0x2190A4, 'green': 0x3A944A,
    'yellow': 0xC88800, 'orange': 0xED5B00, 'red': 0xE62D42,
    'pink': 0xD56199, 'purple': 0x9141AC, 'slate': 0x6F8396,
}
XML = '''<node><interface name="org.freedesktop.impl.portal.Settings">
<property name="version" type="u" access="read"/>
<method name="ReadAll"><arg type="as" direction="in"/>
<arg type="a{sa{sv}}" direction="out"/></method>
<method name="Read"><arg type="s" direction="in"/>
<arg type="s" direction="in"/><arg type="v" direction="out"/></method>
<signal name="SettingChanged"><arg type="s"/><arg type="s"/>
<arg type="v"/></signal></interface></node>'''


def matches(namespace, patterns):
    return not patterns or any(
        not pattern or pattern == namespace or
        (pattern.endswith('*') and namespace.startswith(pattern[:-1]))
        for pattern in patterns)


class SettingsPortal:
    def __init__(self, connection):
        self.connection = connection
        self.settings = Gio.Settings.new('org.gnome.desktop.interface')
        self.schema = self.settings.props.settings_schema
        self.accent = self.read_accent()
        self.signal = self.settings.connect('changed::accent-color', self.changed)
        self.registration = connection.register_object(
            PATH, Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0], self.call,
            lambda *_: GLib.Variant('u', 1), None)

    def read_accent(self):
        if not self.schema.has_key(KEY):
            return None
        color = COLORS.get(self.settings.get_string(KEY))
        if color is None:
            return None
        return GLib.Variant('(ddd)', tuple(
            ((color >> shift) & 255) / 255 for shift in (16, 8, 0)))

    def changed(self, *_):
        accent = self.read_accent()
        if accent == self.accent:
            return
        self.accent = accent
        # The specification treats an out-of-range RGB tuple as unset.
        self.connection.emit_signal(None, PATH, INTERFACE, 'SettingChanged',
            GLib.Variant('(ssv)', (APPEARANCE, KEY,
                accent or GLib.Variant('(ddd)', (-1., -1., -1.)))))

    def call(self, _connection, _sender, _path, _interface, method, parameters, invocation):
        # Reject oversized input before unpacking it. Replies are a single
        # bounded setting; no filesystem, network or subprocess work is needed.
        if parameters.get_size() > 16384:
            invocation.return_dbus_error('org.freedesktop.portal.Error.InvalidArgument',
                                         'Settings request is too large')
            return
        if method == 'ReadAll':
            patterns = parameters.unpack()[0]
            value = {APPEARANCE: {KEY: self.accent}} if (
                self.accent is not None and matches(APPEARANCE, patterns)) else {}
            invocation.return_value(GLib.Variant('(a{sa{sv}})', (value,)))
        elif method == 'Read' and parameters.unpack() == (APPEARANCE, KEY) and self.accent is not None:
            invocation.return_value(GLib.Variant('(v)', (self.accent,)))
        else:
            # NotFound is required for the frontend to try its GTK backend.
            invocation.return_dbus_error('org.freedesktop.portal.Error.NotFound',
                                         'Requested setting not found')

    def close(self):
        self.settings.disconnect(self.signal)
        self.connection.unregister_object(self.registration)


def main():
    loop = GLib.MainLoop()
    backend = None

    def acquired(connection, _name):
        nonlocal backend
        backend = SettingsPortal(connection)

    def stop(*_):
        loop.quit()
        return GLib.SOURCE_REMOVE

    for signum in (signal.SIGTERM, signal.SIGINT):
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signum, stop)
    owner = Gio.bus_own_name(Gio.BusType.SESSION, NAME,
        Gio.BusNameOwnerFlags.DO_NOT_QUEUE, acquired, None, stop)
    try:
        loop.run()
    finally:
        if backend:
            backend.close()
        Gio.bus_unown_name(owner)


if __name__ == '__main__':
    main()
