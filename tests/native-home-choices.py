#!/usr/bin/python3
"""In a QA account, exercise new Home bindings and restore its preferences."""
import os
from pathlib import Path
import sys
import time

assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
assert os.getuid() != 0 and os.environ['XDG_SESSION_DESKTOP'] == 'saffroncore-native'
sys.path.insert(0, '/usr/share/saffroncore')
from welcome import SaffronCore
from gi.repository import GLib, Gio


def settle(condition):
    limit = time.monotonic()+8
    while time.monotonic() < limit:
        GLib.MainContext.default().iteration(False)
        if condition():
            return
        time.sleep(.005)
    raise AssertionError('Home did not apply the selected setting')


app = SaffronCore()
app.set_application_id('org.saffroncore.BetaChoicesQA')
app.register(None)
app.activate()
app.go('devices')
settle(lambda: app.window.get_mapped() and app.device_rows)
source = Gio.Settings.new('org.gnome.desktop.interface')
keys = ['enable-animations', 'text-scaling-factor', 'cursor-blink']
old = {key:source.get_user_value(key) for key in keys}
defaults = Path(GLib.get_user_config_dir())/'mimeapps.list'
prior = defaults.read_bytes() if defaults.exists() else None
try:
    target = ('universal-access',)
    app.device_rows[target].emit('activated')
    dialog = app._native_panels[target]
    settle(dialog.get_mapped)
    for widget, key, invert in ((dialog.reduce, keys[0], True), (dialog.blink, keys[2], False)):
        goal = not source.get_boolean(key)
        widget.set_active(goal != invert)
        settle(lambda: source.get_boolean(key) == goal)
    dialog.scale.set_value(1.15)
    settle(lambda: abs(source.get_double(keys[1])-1.15) < .001)
    dialog.close()
    settle(lambda: dialog.closed)
    print('PASS: reduced motion, cursor blinking and text scaling bindings')

    target = ('applications',)
    app.device_rows[target].emit('activated')
    dialog = app._native_panels[target]
    settle(dialog.get_mapped)
    assert 'x-scheme-handler/https' in dialog.rows and 'text/plain' in dialog.rows
    for kind, row in dialog.rows.items():
        model = row.get_model()
        if model.get_n_items() < 2:
            continue
        index = 0 if row.get_selected() else 1
        row.set_selected(index)
        expected = model.get_string(index)
        settle(lambda: Gio.AppInfo.get_default_for_type(kind, False).get_display_name() == expected)
        print('PASS: changed the default for',kind,'to',expected)
        break
    else:
        print('No type had multiple handlers. Default changes were not tested.')
    dialog.close()
finally:
    for key,value in old.items():
        if value is None:
            source.reset(key)
        else:
            source.set_value(key,value)
    Gio.Settings.sync()
    if prior is not None:
        defaults.write_bytes(prior)
    else:
        defaults.unlink(missing_ok=True)
    app.window.close()
    app.quit()
