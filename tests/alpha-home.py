"""Exercise the 2.1 GTK controls and public updater without account mutations."""
from pathlib import Path
import sys
sys.path.insert(0,'/usr/share/saffroncore')
from welcome import SaffronCore
from gi.repository import Gio,GLib,Gtk
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
app=SaffronCore();app.set_application_id('org.saffroncore.AlphaHomeQA');app.register(None);app.activate()
settings=Gio.Settings.new('org.gnome.shell.extensions.saffroncore')
keys=['productivity-opacity','productivity-artwork','lock-clock-style','lock-clock-size','lock-glass-opacity','lock-show-date','lock-show-greeting']
saved={key:settings.get_user_value(key) for key in keys};errors=[]
def children(widget):
    child=widget.get_first_child()
    while child:
        yield child;yield from children(child);child=child.get_next_sibling()
def exercise():
    try:
        app.go('productivity')
        dropdowns=[w for w in children(app._pages['productivity'][0]) if isinstance(w,Gtk.DropDown)]
        opacity=next(w for w in dropdowns if w.get_model().get_string(0)=='0%')
        opacity.set_selected(3);assert settings.get_int('productivity-opacity')==30
        settings.set_int('productivity-opacity',80);assert opacity.get_selected()==8
        app.go('session')
        page=app._pages['session'][0]
        dropdowns=[w for w in children(page) if isinstance(w,Gtk.DropDown)]
        style=next(w for w in dropdowns if w.get_model().get_string(0)=='Frosted glass')
        style.set_selected(1);assert settings.get_string('lock-clock-style')=='minimal'
        size=next(w for w in dropdowns if w.get_model().get_string(0)=='Compact')
        size.set_selected(2);assert settings.get_int('lock-clock-size')==64
        buttons=[w for w in children(page) if isinstance(w,Gtk.Button)]
        assert any(w.get_label()=='Add standard account' for w in buttons)
        assert not any('password-free' in (w.get_label() or '') for w in buttons)
        assert any(w.get_label()=='Change my password' for w in buttons)
        app.go('updates')
        texts=' '.join(w.get_text() for w in children(app._pages['updates'][0]) if isinstance(w,Gtk.Label))
        assert 'Internal alpha' not in texts
        assert app._update_pages is not None
        assert any(isinstance(w,Gtk.Button) and w.get_label()=='Check for updates' for w in children(app._pages['updates'][0]))
        print('PASS: real opacity/style/size bindings; protected account actions; integrated public updater reachable')
    except Exception as error:errors.append(error)
    finally:
        for key,value in saved.items():
            if value is None:settings.reset(key)
            else:settings.set_value(key,value)
        Gio.Settings.sync();app.quit()
    return False
GLib.timeout_add(800,exercise);app.run(['alpha-home-qa'])
if errors:raise errors[0]
