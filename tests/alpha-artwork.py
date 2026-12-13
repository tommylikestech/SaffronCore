"""Bounded image handling, in the disposable guest under the graphical user."""
import os, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0,'/usr/share/saffroncore')
import media_artwork as art
import gi
gi.require_version('GdkPixbuf','2.0')
from gi.repository import GdkPixbuf
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
folder=Path.home()/'.cache/saffroncore-alpha-fixture';folder.mkdir(parents=True,exist_ok=True)
image=GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB,False,8,600,400)
image.fill(0xb87c63ff);image.savev(str(folder/'cover.png'),'png',[],[])
image.fill(0x435980ff);image.savev(str(folder/'next.png'),'png',[],[])
path=subprocess.check_output(['/usr/bin/python3','/usr/share/saffroncore/media_artwork.py',(folder/'cover.png').as_uri()],text=True).strip()
small=GdkPixbuf.Pixbuf.new_from_file(path)
assert (small.get_width(),small.get_height())==(96,64)
for url in ['http://example.test/art.png','ftp://example.test/a','https://user:secret@example.test/art','file://example.test/a','data:image/png,abc','https://example.test/\nart']:
    try:art.validate_url(url)
    except ValueError:pass
    else:raise AssertionError(url)
for name,data in [('bad.png',b'<svg/>'),('large.png',b'\x89PNG\r\n\x1a\n'+b'x'*(4*1024**2))]:
    p=folder/name;p.write_bytes(data)
    assert subprocess.run(['/usr/bin/python3','/usr/share/saffroncore/media_artwork.py',p.as_uri()],capture_output=True,timeout=12).returncode!=0
fifo=folder/'pipe';os.mkfifo(fifo)
try:
    assert subprocess.run(['/usr/bin/python3','/usr/share/saffroncore/media_artwork.py',fifo.as_uri()],capture_output=True,timeout=12).returncode!=0
finally:fifo.unlink()
print('PASS: scaled PNG cover; bad schemes/credentials/SVG/oversize/FIFO rejected; helper stays bounded')
