#!/usr/bin/python3
"""Run real GTK control-hub navigation, search, responsive UI and settings bindings."""
from pathlib import Path
import sys
import time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
sys.path.insert(0,'/usr/share/saffroncore')
from welcome import SaffronCore
from preferences import matches
from desktop_settings import native_session
from gi.repository import Gio,GLib,Gtk
app=SaffronCore();app.set_application_id('org.saffroncore.Home20QA');app.register(None);app.activate()
errors=[]
preview_deadline=time.monotonic()+5
def exercise():
    # Cold live media may decode the asynchronous preview after 700 ms.
    # Wait for the actual job with a bound instead of guessing its duration.
    if app._preview_jobs and time.monotonic()<preview_deadline:
        return True
    try:
        assert sum(scroll.get_child() is not None for scroll,_ in app._pages.values())==1
        def descendants(widget):
            child=widget.get_first_child()
            while child:
                yield child
                yield from descendants(child)
                child=child.get_next_sibling()
        previews=[item for item in descendants(app._pages['home'][0]) if isinstance(item,Gtk.Picture)]
        assert len(previews)==1
        texture=previews[0].get_paintable()
        assert texture and 0<texture.get_intrinsic_width()<=420 and 0<texture.get_intrinsic_height()<=292
        for key,row in app.rows.items():
            app.nav.select_row(row)
            assert app._pages[key][0].get_child() is not None,key
        assert matches('tap click')==['devices']
        assert matches('Font')==['appearance']
        app.find_settings.set_text('brightness' if native_session() else 'night light');app.filter_preferences()
        assert [key for key,row in app.rows.items() if row.get_visible()]==['devices']
        app.open_first_match();assert app.stack.get_visible_child_name()=='devices'
        app.find_settings.set_text('no_such_setting');app.filter_preferences()
        assert app.no_matches.get_visible()
        app.go('session');assert all(row.get_visible() for row in app.rows.values())
        source=Gio.Settings.new('org.gnome.desktop.session');previous=source.get_user_value('idle-delay')
        try:
            source.set_uint('idle-delay',300)
            row=app.preference_choice(source,'idle-delay','Test','',[(60,'1 minute'),(300,'5 minutes')])
            dropdown=row.get_last_child();assert dropdown.get_selected()==1
            dropdown.set_selected(0);assert source.get_uint('idle-delay')==60
        finally:
            source.set_value('idle-delay',previous) if previous is not None else source.reset('idle-delay')
        app.go('home')
        assert app._focus_timer==0
        assert app.update_pages().window is app.window
        assert not app.update_pages().install_button.get_visible()
        assert not app.update_pages().package_install.get_visible()
        assert matches('ota usb')==['updates']
        assert matches('packages debian')==['packages']
        print('PASS: bounded thumbnail, thirteen lazy pages, integrated updates, local settings search, no-results recovery and unsigned idle-delay binding')
    except Exception as error: errors.append(error)
    finally: GLib.timeout_add(1000,lambda:(app.quit(),False)[1])
    return False
GLib.timeout_add(100,exercise)
app.run(['home-20-qa'])
if errors:raise errors[0]
