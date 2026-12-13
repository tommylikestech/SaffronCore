#!/usr/bin/python3
"""Visible GTK benchmark of the installed wallpaper path in disposable QEMU.

This isolates decoding and UI responsiveness, not whole-desktop frame timing.
"""
from pathlib import Path
import hashlib
import json
import sys
import time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
sys.path.insert(0, '/usr/share/saffroncore/native')
import shell
from gi.repository import Adw, Gdk, Gio, GLib, Gtk

app = Adw.Application(application_id='org.saffroncore.QA.Wallpaper')
app.connect('activate',lambda *_: None)
app.register(None)
window = Gtk.ApplicationWindow(application=app, title='Wallpaper benchmark')
window.set_default_size(900, 600)
picture = Gtk.Picture(content_fit=Gtk.ContentFit.COVER)
window.set_child(picture)
monitor = Gdk.Display.get_default().get_monitors().get_item(0)
class Host:
    interface = Gio.Settings.new('org.gnome.desktop.interface')
    background = Gio.Settings.new('org.gnome.desktop.background')
    surfaces = [{'kind':'background', 'picture':picture, 'monitor':monitor}]
host = Host()
try:
    from wallpaper import WallpaperLoader
    host.wallpapers = WallpaperLoader()
except ImportError:
    pass
window.present()
last = time.monotonic()
gaps = []
result = {'source_sha256':hashlib.sha256(Path(shell.__file__).read_bytes()).hexdigest(),
          'scope':'visible GTK installed wallpaper path; not full desktop frame timing'}
def heartbeat():
    global last
    now = time.monotonic()
    gaps.append((now-last)*1000)
    last = now
    return True
def changed(*_):
    if picture.get_paintable() is not None and 'started' in result and 'ready_ms' not in result:
        result['ready_ms'] = (time.monotonic()-result['started'])*1000
        GLib.timeout_add(400, finish)
def finish():
    result.pop('started',None)
    result['ui_max_gap_ms'] = max(gaps)
    result['pss_mib'] = next(int(line.split()[1])/1024 for line in Path('/proc/self/smaps_rollup').read_text().splitlines() if line.startswith('Pss:'))
    print(json.dumps(result),flush=True)
    if hasattr(host,'wallpapers'):
        host.wallpapers.close()
    app.quit()
    return False
def start():
    gaps.clear()
    result['started'] = time.monotonic()
    shell.Desktop.render_backgrounds(host)
    result['dispatch_ms'] = (time.monotonic()-result['started'])*1000
    return False
picture.connect('notify::paintable',changed)
GLib.timeout_add(16,heartbeat)
GLib.timeout_add(700,start)
GLib.timeout_add_seconds(20,lambda:(app.quit(),False)[1])
app.run([])
assert 'ready_ms' in result, 'Wallpaper never became ready'
