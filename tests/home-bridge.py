#!/usr/bin/python3
"""Run as the graphical VM user; test Home's Python-to-shell Focus bridge."""
import sys
sys.path.insert(0, '/usr/share/saffroncore')
from welcome import SaffronCore
from gi.repository import Gio, GLib

class Bridge(SaffronCore):
    def command_line(self, *_):
        return 0


app = Bridge()
app.set_application_id('org.saffroncore.HomeBridgeTest')
app.register(None)
errors = []
app.notify = errors.append
focus = Gio.Settings.new('org.gnome.shell.extensions.saffroncore')
banners = Gio.Settings.new('org.gnome.desktop.notifications')
original = banners.get_boolean('show-banners')

def settle():
    loop = GLib.MainLoop()
    GLib.timeout_add(1500, lambda: (loop.quit(), False)[1])
    loop.run()
    assert not errors, errors

try:
    focus.set_int64('focus-until', 0)
    settle()
    banners.set_boolean('show-banners', True)
    app.shell_action('ToggleFocus')
    settle()
    assert focus.get_int64('focus-until') > GLib.get_real_time() // 1000000
    assert not banners.get_boolean('show-banners')
    app.shell_action('ToggleFocus')
    settle()
    assert focus.get_int64('focus-until') == 0
    assert banners.get_boolean('show-banners')
    print('PASS: Home starts/stops shell Focus over its application bus connection')
finally:
    focus.set_int64('focus-until', 0)
    settle()
    banners.set_boolean('show-banners', original)
    Gio.Settings.sync()
    app.run(['saffroncore-home-bridge-test'])
