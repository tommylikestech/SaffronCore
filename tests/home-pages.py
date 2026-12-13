#!/usr/bin/python3
"""Exercise the real lazy Home pages, settings bindings and Focus timer."""
from pathlib import Path
import sys
import time

assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
sys.path.insert(0, '/usr/share/saffroncore')
from welcome import SaffronCore
from gi.repository import Gio, GLib, Gtk, Pango

app = SaffronCore()
app.set_application_id('org.saffroncore.HomePagesQA')
app.register(None)
app.activate()
interface = Gio.Settings.new('org.gnome.desktop.interface')
original_font = interface.get_user_value('font-name')
focus = Gio.Settings.new('org.gnome.shell.extensions.saffroncore')
original_until = focus.get_int64('focus-until')
errors = []

def children(widget):
    child = widget.get_first_child()
    while child:
        yield child
        yield from children(child)
        child = child.get_next_sibling()

def exercise():
    try:
        assert sum(scroll.get_child() is not None for scroll, _ in app._pages.values()) == 1
        assert app._focus_timer == 0
        for key, row in app.rows.items():
            app.nav.select_row(row)
            first = app._pages[key][0].get_child()
            assert first is not None, key
            app.nav.select_row(app.rows['home'])
            app.nav.select_row(row)
            assert app._pages[key][0].get_child() is first, key
        app.nav.select_row(app.rows['home'])
        focus.set_int64('focus-until', int(time.time()) + 60)
        app.update_focus()
        assert app._focus_timer
        app.nav.select_row(app.rows['appearance'])
        assert app._focus_timer == 0
        fonts = [widget for widget in children(app._pages['appearance'][0]) if isinstance(widget, Gtk.FontDialogButton)]
        assert len(fonts) == 3
        fonts[0].set_font_desc(Pango.FontDescription.from_string('Inter 12'))
        assert interface.get_string('font-name') == 'Inter 12'
        app.restore_fonts(interface)
        assert fonts[0].get_font_desc().to_string() == 'Inter 11'
        print(f'PASS: all {len(app.rows)} Home pages open and retain state; Focus timer stops off-page; font chooser binding and restore work')
    except Exception as error:
        errors.append(error)
    finally:
        focus.set_int64('focus-until', original_until)
        if original_font is None:
            interface.reset('font-name')
        else:
            interface.set_value('font-name', original_font)
        Gio.Settings.sync()
        GLib.timeout_add(1000, lambda: (app.quit(), False)[1])
    return False

GLib.timeout_add(750, exercise)
app.run(['home-pages-qa'])
if errors:
    raise errors[0]
