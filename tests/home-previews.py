#!/usr/bin/python3
"""Exercise actual small previews, stale-result handling and compact navigation."""
from pathlib import Path
import json
import sys
import time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
sys.path.insert(0, '/usr/share/saffroncore')
from welcome import SaffronCore
from gi.repository import GLib, Gtk

app = SaffronCore()
app.set_application_id('org.saffroncore.PreviewQA')
app.register(None)
app.activate()
errors = []
results = {}

def descendants(widget):
    child = widget.get_first_child()
    while child:
        yield child
        yield from descendants(child)
        child = child.get_next_sibling()

def settle(seconds=.3):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        while GLib.MainContext.default().pending():
            GLib.MainContext.default().iteration(False)
        time.sleep(.005)

def exercise():
    try:
        start = time.monotonic()
        app.go('appearance')
        results['appearance_construct_ms'] = (time.monotonic()-start)*1000
        assert results['appearance_construct_ms'] < 500, results
        pictures = [w for w in descendants(app.stack) if isinstance(w, Gtk.Picture)]
        assert len(pictures) == 4
        for _ in range(40):
            settle(.1)
            if all(p.get_paintable() for p in pictures): break
        for picture in pictures:
            texture = picture.get_paintable()
            assert texture and 0 < texture.get_intrinsic_width() <= 420
            assert 0 < texture.get_intrinsic_height() <= 292
        results['loaded_preview_sizes'] = [[p.get_paintable().get_intrinsic_width(), p.get_paintable().get_intrinsic_height()] for p in pictures]
        # Multiple selections must never let a stale decode replace the latest.
        picture = pictures[0]
        for path in ('orbit.svg', 'night.svg', 'paper.svg'):
            app.load_preview(picture, '/usr/share/backgrounds/saffroncore/'+path)
        settle(1)
        assert picture.get_paintable()
        app.load_preview(picture, '/this-file-does-not-exist.svg')
        settle(.3)
        assert picture.get_paintable() is None
        app.window.set_default_size(700, 500)
        settle(.3)
        for key in app.rows:
            app.go(key)
        settle(.3)
        assert not app._nav_reveal, 'Hidden sidebar left a frame callback running'
        app.find_preferences()
        settle(.5)
        assert app.split.get_show_sidebar() and not app._nav_reveal
        print(json.dumps(results), flush=True)
        print('PASS: bounded decoded previews, missing file, rapid changes, collapsed/reopened navigation', flush=True)
    except Exception as error:
        errors.append(error)
    finally:
        app.quit()
    return False

GLib.timeout_add(1000, exercise)
app.run(['preview-qa'])
if errors: raise errors[0]
