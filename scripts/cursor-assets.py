#!/usr/bin/env python3
"""Build the original SaffronCore cursor set from editable vector paths."""
from pathlib import Path
import shutil,subprocess,tempfile

root=Path(__file__).resolve().parents[1]/'packages/saffroncore-desktop/root/usr/share/icons/SaffronCore-Cursor'
(root/'cursors').mkdir(parents=True,exist_ok=True)
(root/'index.theme').write_text('[Icon Theme]\nName=SaffronCore Cursor\nComment=Original warm-outline SaffronCore pointers\nInherits=Adwaita\n')
arrow='<path d="M4 2v18l4.5-4.5L12 23l3-1.5-3.5-7.5H19z"/>'
shapes={
 'default':(arrow,4,2),
 'pointer':('<path d="M9 12V3a2 2 0 0 1 4 0v7l1-1 6 2v7l-3 4h-7l-6-8a2 2 0 0 1 3-2l2 2z"/>',11,2),
 'text':('<path d="M8 3h8M12 3v18m-4 0h8" fill="none"/>',12,12),
 'crosshair':('<path d="M12 2v20M2 12h20" fill="none"/><circle cx="12" cy="12" r="3"/>',12,12),
 'move':('<path d="M12 2 8 6h3v5H6V8l-4 4 4 4v-3h5v5H8l4 4 4-4h-3v-5h5v3l4-4-4-4v3h-5V6h3z"/>',12,12),
 'ew-resize':('<path d="m2 12 5-5v4h10V7l5 5-5 5v-4H7v4z"/>',12,12),
 'ns-resize':('<path d="m12 2-5 5h4v10H7l5 5 5-5h-4V7h4z"/>',12,12),
 'nwse-resize':('<path d="M4 4h7L8 7l9 9 3-3v7h-7l3-3-9-9-3 3z"/>',12,12),
 'nesw-resize':('<path d="M20 4v7l-3-3-9 9 3 3H4v-7l3 3 9-9-3-3z"/>',12,12),
 'not-allowed':('<circle cx="12" cy="12" r="9"/><path d="m6 6 12 12" fill="none"/>',12,12),
 'grab':('<path d="M7 12V6a1.5 1.5 0 0 1 3 0V4a1.5 1.5 0 0 1 3 0v2a1.5 1.5 0 0 1 3 0v2a1.5 1.5 0 0 1 3 0v9l-3 5H9l-6-8a2 2 0 0 1 3-2l1 1z"/>',12,12),
 'grabbing':('<path d="M5 10V8a2 2 0 0 1 4-1 2 2 0 0 1 4 0 2 2 0 0 1 4 1 2 2 0 0 1 3 2v7l-4 5H9l-5-8a2 2 0 0 1 1-4z"/>',12,12),
 'help':(arrow+'<path d="M17 3a2 2 0 1 1 3 2l-2 2m0 3v.1" fill="none"/>',4,2),
}
aliases={'left_ptr':'default','arrow':'default','top_left_arrow':'default','hand1':'pointer','hand2':'pointer','pointing_hand':'pointer','xterm':'text','ibeam':'text','cross':'crosshair','fleur':'move','all-scroll':'move','h_double_arrow':'ew-resize','sb_h_double_arrow':'ew-resize','v_double_arrow':'ns-resize','sb_v_double_arrow':'ns-resize','size_fdiag':'nwse-resize','size_bdiag':'nesw-resize','top_left_corner':'nwse-resize','bottom_right_corner':'nwse-resize','top_right_corner':'nesw-resize','bottom_left_corner':'nesw-resize','left_side':'ew-resize','right_side':'ew-resize','top_side':'ns-resize','bottom_side':'ns-resize','openhand':'grab','closedhand':'grabbing','crossed_circle':'not-allowed','forbidden':'not-allowed','question_arrow':'help','left_ptr_watch':'progress','watch':'wait'}
with tempfile.TemporaryDirectory(prefix='saffroncore-cursors-') as folder:
    work=Path(folder)
    for name in [*shapes,'wait','progress']:
        lines=[]
        for size in (24,32,48,64):
            frames=12 if name in ('wait','progress') else 1
            for frame in range(frames):
                if frames>1:
                    content=(arrow if name=='progress' else '')+f'<g transform="rotate({frame*30} 15 15)"><circle cx="15" cy="15" r="6"/><path d="M15 9a6 6 0 0 1 6 6" fill="none" stroke="#fff8eb" stroke-width="2.5"/></g>'
                    x,y=(4,2) if name=='progress' else (15,15)
                else:content,x,y=shapes[name]
                svg=work/'cursor.svg';png=work/f'{name}-{size}-{frame}.png'
                svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24"><g fill="#202837" stroke="#ffd8bb" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round">'+content+'</g></svg>')
                subprocess.run(['rsvg-convert','-w',str(size),'-h',str(size),'-o',str(png),str(svg)],check=True)
                lines.append(f'{size} {round(x*size/24)} {round(y*size/24)} {png} 70')
        config=work/'cursor.conf';config.write_text('\n'.join(lines)+'\n')
        subprocess.run(['xcursorgen',str(config),str(root/'cursors'/name)],check=True)
for alias,target in aliases.items():
    shutil.copyfile(root/'cursors'/target,root/'cursors'/alias)
