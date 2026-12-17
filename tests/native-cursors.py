#!/usr/bin/python3
"""Check actual Xcursor images, sizes, frame counts, and pointer hotspots."""
from pathlib import Path
import struct
import sys

path = Path(sys.argv[1] if len(sys.argv)>1 else '/usr/share/icons/SaffronCore-Cursor/cursors')
expected = {24, 30, 32, 36, 40, 42, 48, 56, 60, 64, 72, 80, 84, 96, 112, 128}
files = {p.name:p.read_bytes() for p in path.iterdir()}
for group in ('default left_ptr arrow', 'pointer hand2 pointing_hand', 'text xterm ibeam',
              'wait watch', 'progress left_ptr_watch busy', 'nwse-resize nw-resize se-resize',
              'ns-resize n-resize s-resize row-resize', 'ew-resize e-resize w-resize col-resize',
              'copy dnd-copy', 'not-allowed no-drop', 'grab openhand', 'grabbing closedhand'):
    assert len({files[k] for k in group.split()}) == 1
for name, data in files.items():
    magic, header, version, count = struct.unpack_from('<4sIII',data)
    assert magic==b'Xcur' and header==16
    images = {}
    for i in range(count):
        kind, nominal, offset = struct.unpack_from('<3I',data,header+12*i)
        length, typ, size, _, w, h, x, y, delay = struct.unpack_from('<9I',data,offset)
        assert length==36 and typ==kind==0xfffd0002 and size==nominal==w==h, name
        assert x<w and y<h and offset+length+4*w*h<=len(data)
        frames = images.setdefault(size,[])
        if frames:
            assert (x,y)==frames[0] and delay>0
        frames.append((x,y))
        if name in ('default','progress','copy'):
            assert (x,y)==(round(4*size/24),round(2*size/24))
    assert set(images)==expected, name
    n = 12 if data in (files['wait'],files['progress']) else 1
    assert all(len(frames)==n for frames in images.values())
print('PASS',len(files),'cursors,',len(expected),'sizes, hotspots, aliases and frames')
