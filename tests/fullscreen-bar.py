#!/usr/bin/python3
"""Disposable graphical VM only; verify the bar does not intercept fullscreen."""
import json
import sys
import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gio, GLib, Gtk

bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
failed = []
app = Gtk.Application(application_id='org.saffroncore.FullscreenTest')

def inspect(window):
    try:
        state = json.loads(bus.call_sync('org.gnome.Shell', '/org/saffroncore/TestProbe',
            'org.saffroncore.TestProbe', 'Read', None, GLib.VariantType('(s)'),
            Gio.DBusCallFlags.NONE, 3000, None).unpack()[0])
        assert window.is_fullscreen(), 'Test window never entered fullscreen'
        assert not state['bar'] and not state['edge'], state
        print('PASS: fullscreen hides both bar and reveal edge')
    except Exception as error:
        failed.append(error)
    finally:
        app.quit()
    return GLib.SOURCE_REMOVE

def activate(application):
    window = Gtk.ApplicationWindow(application=application, title='Fullscreen QA')
    window.fullscreen()
    window.present()
    GLib.timeout_add(2000, inspect, window)

app.connect('activate', activate)
app.run([])
if failed:
    print(failed[0], file=sys.stderr)
    sys.exit(1)
