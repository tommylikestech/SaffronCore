#!/usr/bin/python3
"""Real native portal/libadwaita integration in the disposable VM.

Changes actual preferences briefly, then restores their explicit/unset state.
Run in the active native session with its session bus and Wayland environment.
"""
import json
import os
from pathlib import Path
import signal
import time
import gi
gi.require_version('Adw', '1')
from gi.repository import Adw, Gio, GLib

assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
frontend = 'org.freedesktop.portal.Desktop'
backend = 'org.freedesktop.impl.portal.desktop.saffroncore'
gtk = 'org.freedesktop.impl.portal.desktop.gtk'
path = '/org/freedesktop/portal/desktop'
appearance = 'org.freedesktop.appearance'
desktop = 'org.gnome.desktop.interface'
events = []


def call(name, method, signature, args):
    interface = 'org.freedesktop.portal.Settings' if name == frontend else 'org.freedesktop.impl.portal.Settings'
    return bus.call_sync(name, path, interface, method,
        GLib.Variant(signature, args), None, Gio.DBusCallFlags.NONE, 5000, None)


def read(name, namespace, key):
    reply = call(name, 'ReadOne' if name == frontend else 'Read', '(ss)', (namespace, key))
    return reply.get_child_value(0).get_variant()


def all_values(name, patterns):
    return call(name, 'ReadAll', '(as)', (patterns,)).unpack()[0]


def pump_until(predicate):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        while GLib.MainContext.default().iteration(False):
            pass
        if predicate():
            return
        time.sleep(.02)
    raise AssertionError('Appearance state or change signal did not arrive')


interface = Gio.Settings.new(desktop)
accessibility = Gio.Settings.new('org.gnome.desktop.a11y.interface')
tracked = ((interface, 'accent-color'), (interface, 'color-scheme'),
           (interface, 'font-name'), (interface, 'enable-animations'),
           (accessibility, 'high-contrast'))
original = [(settings, key, settings.get_user_value(key)) for settings, key in tracked]
subscription = bus.signal_subscribe(frontend, 'org.freedesktop.portal.Settings',
    'SettingChanged', path, None, Gio.DBusSignalFlags.NONE,
    lambda *args: events.append(args[-1].unpack()))
results = {}
try:
    # The frontend must merge, not discard, GTK's other namespaces and variants.
    existing = all_values(gtk, [])
    merged = all_values(frontend, [])
    for namespace, values in existing.items():
        for key, value in values.items():
            if namespace != 'org.gnome.fontconfig':  # Its serial can advance.
                assert merged[namespace][key] == value, (namespace, key)
    results['gtk_namespaces_preserved'] = sorted(existing)
    for patterns in ([], [''], [appearance], ['org.freedesktop.*']):
        assert 'accent-color' in all_values(backend, patterns)[appearance]
    assert all_values(backend, ['org.gnome.*']) == {}
    assert all_values(backend, ['missing']) == {}
    try:
        read(backend, desktop, 'font-name')
        raise AssertionError('Unknown setting unexpectedly returned')
    except GLib.Error as error:
        assert Gio.DBusError.get_remote_error(error) == 'org.freedesktop.portal.Error.NotFound'
    try:
        all_values(backend, ['x' * 20000])
        raise AssertionError('Oversized request accepted')
    except GLib.Error as error:
        assert Gio.DBusError.get_remote_error(error) == 'org.freedesktop.portal.Error.InvalidArgument'
    assert read(frontend, desktop, 'font-name').unpack() == interface.get_string('font-name')
    results['filters_errors_size_limit'] = 'passed'

    Adw.init()
    style = Adw.StyleManager.get_default()
    colors = ('blue', 'teal', 'green', 'yellow', 'orange', 'red', 'pink', 'purple', 'slate')
    measured = {}
    for color in colors:
        previous = interface.get_string('accent-color')
        start = len(events)
        interface.set_string('accent-color', color)
        Gio.Settings.sync()
        expected = getattr(Adw.AccentColor, color.upper())
        pump_until(lambda: style.get_accent_color() == expected and (
            previous == color or any(event[:2] == (appearance, 'accent-color') for event in events[start:])))
        rgba = Adw.AccentColor.to_rgba(expected)
        actual = read(frontend, appearance, 'accent-color')
        assert actual.get_type_string() == '(ddd)'
        assert all(abs(a-b) < .000001 for a,b in zip(actual.unpack(), (rgba.red, rgba.green, rgba.blue)))
        measured[color] = actual.unpack()
    results['live_accents'] = measured

    for value, numeric in (('prefer-dark', 1), ('prefer-light', 2)):
        interface.set_string('color-scheme', value)
        Gio.Settings.sync()
        pump_until(lambda: read(frontend, appearance, 'color-scheme').unpack() == numeric
                   and style.get_dark() == (numeric == 1))
    for enabled in (True, False):
        accessibility.set_boolean('high-contrast', enabled)
        Gio.Settings.sync()
        pump_until(lambda: read(frontend, appearance, 'contrast').unpack() == int(enabled)
                   and style.get_high_contrast() == enabled)
        interface.set_boolean('enable-animations', enabled)
        Gio.Settings.sync()
        pump_until(lambda: read(frontend, desktop, 'enable-animations').unpack() == enabled)
    interface.set_string('font-name', 'Inter 12')
    Gio.Settings.sync()
    pump_until(lambda: read(frontend, desktop, 'font-name').unpack() == 'Inter 12')
    results['live_scheme_contrast_motion_font'] = 'passed'

    def owner_pid():
        return bus.call_sync('org.freedesktop.DBus', '/org/freedesktop/DBus',
            'org.freedesktop.DBus', 'GetConnectionUnixProcessID',
            GLib.Variant('(s)', (backend,)), None, Gio.DBusCallFlags.NONE, 5000, None).unpack()[0]

    old_pid = owner_pid()
    assert Path(f'/proc/{old_pid}').stat().st_uid == os.getuid()
    assert b'/usr/share/saffroncore/native/settings_portal.py' in Path(f'/proc/{old_pid}/cmdline').read_bytes()
    os.kill(old_pid, signal.SIGTERM)
    pump_until(lambda: not bus.call_sync('org.freedesktop.DBus', '/org/freedesktop/DBus',
        'org.freedesktop.DBus', 'NameHasOwner', GLib.Variant('(s)', (backend,)),
        None, Gio.DBusCallFlags.NONE, 5000, None).unpack()[0])
    assert read(frontend, appearance, 'accent-color').unpack() == measured['slate']
    assert owner_pid() != old_pid
    assert read(frontend, desktop, 'font-name').unpack() == 'Inter 12'
    interface.set_string('accent-color', 'orange')
    Gio.Settings.sync()
    pump_until(lambda: style.get_accent_color() == Adw.AccentColor.ORANGE)
    results['backend_restart_reactivation_and_live_signal'] = 'passed'
finally:
    for settings, key, value in original:
        if value is None:
            settings.reset(key)
        else:
            settings.set_value(key, value)
    Gio.Settings.sync()
    bus.signal_unsubscribe(subscription)
    for settings, key, value in original:
        assert settings.get_user_value(key) == value, 'Preference not restored: '+key
print(json.dumps(results, indent=2))
