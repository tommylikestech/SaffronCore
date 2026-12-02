#!/usr/bin/python3
"""Selected settings rows remain fully visible, including their CSS padding."""
from pathlib import Path
import sys
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
sys.path.insert(0, '/usr/share/saffroncore')
from welcome import SaffronCore
from gi.repository import GLib

app = SaffronCore()
app.set_application_id('org.saffroncore.HomeNavigationQA')
app.register(None)
app.activate()
pages = iter(['updates', 'packages', 'home', 'hardware', 'updates'])
errors = []

def step():
    try:
        key = next(pages)
    except StopIteration:
        app.quit()
        return False
    app.go(key)
    def check():
        try:
            valid, bounds = app.rows[key].compute_bounds(app.nav_scroll)
            assert valid
            assert bounds.get_y() >= -1, (key, bounds.get_y())
            assert bounds.get_y() + bounds.get_height() <= app.nav_scroll.get_height() + 1, key
        except Exception as error:
            errors.append(error)
        GLib.timeout_add(100, step)
        return False
    GLib.timeout_add(300, check)
    return False

GLib.timeout_add(700, step)
app.run(['home-navigation-qa'])
if errors:
    raise errors[0]
print('PASS: selected navigation rows stay fully visible, including CSS padding')
