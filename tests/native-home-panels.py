#!/usr/bin/python3
"""Exercise the installed Home rows and real dialogs inside a disposable native VM."""
from pathlib import Path
import os
import sys
import time

assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
assert os.getuid() != 0 and os.environ['XDG_SESSION_DESKTOP'] == 'saffroncore-native'
sys.path[:0] = ['/usr/share/saffroncore', '/usr/share/saffroncore-recovery-update']
from welcome import SaffronCore
from gi.repository import GLib


def settle(condition, target):
    limit = time.monotonic() + 6
    while time.monotonic() < limit:
        GLib.MainContext.default().iteration(False)
        if condition():
            return
        time.sleep(.005)
    raise AssertionError(target)


app = SaffronCore()
app.set_application_id('org.saffroncore.NativePanelsQA')
app.register(None)
app.activate()
try:
    app.go('devices')
    settle(lambda: app.window.get_mapped() and app.device_rows, 'Home')
    for name in ('network', 'wifi', 'bluetooth', 'display', 'sound', 'power',
                 'keyboard', 'mouse', 'system/datetime', 'system/users','applications','universal-access'):
        args = tuple(name.split('/'))
        row = app.device_rows[args]
        assert row.get_visible() and row.get_sensitive(), name
        row.emit('activated')
        dialog = app._native_panels[args]
        settle(lambda: dialog.get_mapped() and dialog.get_width() > 0, name)
        assert app.window.get_visible_dialog() == dialog, name
        print(name, dialog.get_title(), dialog.get_width(), dialog.get_height(), flush=True)
        # The accounts dialog inhibits close until its asynchronous lookup finishes.
        settle(dialog.get_can_close, name)
        dialog.close()
        settle(lambda: not dialog.get_mapped() and dialog.closed, name)
    print('PASS: all twelve native Home settings dialogs open and close')
finally:
    app.window.close()
    app.quit()
