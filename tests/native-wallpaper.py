#!/usr/bin/python3
"""Real decoding, cancellation, queue/cache bounds and invalid-input handling."""
from pathlib import Path
import sys
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
sys.path.insert(0,'/usr/share/saffroncore/native')
from wallpaper import WallpaperLoader
from gi.repository import GLib
loader=WallpaperLoader()
loop=GLib.MainLoop()
results={}
finished=False
orbit='/usr/share/backgrounds/saffroncore/orbit.svg'
paper='/usr/share/backgrounds/saffroncore/paper.svg'
def received(key):
    return lambda pixbuf: results.__setitem__(key,pixbuf)
loader.load('replace',orbit,1280,800,received('stale'))
loader.load('replace',paper,320,200,received('latest'))
loader.load('cancel',orbit,320,200,received('cancelled'))
loader.cancel('cancel')
loader.load('missing','/not/a/real/wallpaper',320,200,received('missing'))
loader.load('oversized',orbit,40000,40000,received('oversized'))
for index in range(22):
    loader.load(index,orbit,128+index,80+index,received(index))
assert len(loader._pending)<=loader.MAX_PENDING
assert len(loader._wanted)<=loader.MAX_PENDING+1
def check():
    global finished
    if loader._busy or loader._pending:
        return True
    assert 'stale' not in results and 'cancelled' not in results
    assert results['latest'] is not None and results['latest'].get_width()<=320
    assert results['missing'] is None and results['oversized'] is None
    assert len(loader._cache)<=8 and loader._cache_bytes<=loader.CACHE_BYTES
    loader.close()
    assert not loader.load('closed',orbit,100,100,received('closed'))
    assert 'closed' not in results
    print('PASS: actual SVG decoding, latest selection, cancellation, bounded queue/cache, invalid dimensions/file and shutdown',flush=True)
    finished=True
    loop.quit()
    return False
GLib.timeout_add(50,check)
GLib.timeout_add_seconds(20,lambda: (loop.quit(),False)[1])
loop.run()
assert finished, 'Wallpaper tests timed out or failed in a callback'
