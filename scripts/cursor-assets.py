#!/usr/bin/env python3
"""Build the original SaffronCore cursor set from editable vector paths."""
from pathlib import Path
import shutil,subprocess,tempfile

root=Path(__file__).resolve().parents[1]/'packages/saffroncore-desktop/root/usr/share/icons/SaffronCore-Cursor'
(root/'cursors').mkdir(parents=True,exist_ok=True)
(root/'index.theme').write_text('[Icon Theme]\nName=SaffronCore Cursor\nComment=SaffronCore ink and gold pointers\nInherits=Adwaita\n')
# All coordinates and hotspots use the same logical 24px grid.
sizes = (24, 30, 32, 36, 40, 42, 48, 56, 60, 64, 72, 80, 84, 96, 112, 128)
ink, paper, gold = '#182030', '#fffcf5', '#ffaf37'
arrow = ('<path d="M3.8 2.6Q3.65 1.35 4.7 2.1L19 12.35Q20.1 13.22 18.6 13.43'
         'L13.2 14.24 16.22 19.8Q16.87 21 15.56 21.57L13.46 22.5Q12.36 22.94 11.88 21.97'
         'L9.16 16.05 5.75 19.25Q4.74 20.16 4.65 18.91Z"/>'
         f'<path d="M6.25 6.2 13.8 11.75 8.84 11.8Z" stroke="none" fill="{gold}"/>')
cuff = f'<path d="M11 19.1h5" stroke="{gold}" stroke-width="1.7"/>'
hand = ('<path d="M8.5 12.4V3.6a2 2 0 0 1 4 0V8a2.1 2.1 0 0 1 3.35.82'
        ' 2.2 2.2 0 0 1 3.15 1.34q3-.22 2.6 3.85l-.54 3.34Q20.5 20.4 18 22H10'
        'L3.15 13.3Q2.1 11.4 4 10.52 5.4 9.9 8.5 12.4Z"/>'+cuff)


def line(path):
    return (f'<path d="{path}" fill="none" stroke="{paper}" stroke-width="4"/>'
            f'<path d="{path}" fill="none" stroke="{ink}" stroke-width="2"/>')


beam = line('M8 3Q11 3 12 4Q13 3 16 3M12 4V20M8 21Q11 21 12 20Q13 21 16 21')
resize = '<path d="M1.5 12 7 6.5v4H17v-4l5.5 5.5-5.5 5.5v-4H7v4z"/>'
ring = '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="7" fill="none" stroke-width="2.4"/>'
lens = '<path d="M15 17.6a9 9 0 1 1 2.6-2.6l4.6 4.5q1 1-1.7 2.7-1 0-1.6-.6Z"/>'
shapes = {
    'default': (arrow,4,2),
    'pointer': (hand,10.5,2),
    'text': (beam,12,12),
    'vertical-text': (f'<g transform="rotate(90 12 12)">{beam}</g>',12,12),
    'crosshair': (line('M12 2V9M12 15V22M2 12H9M15 12H22')+'<circle cx="12" cy="12" r="1.5"/>',12,12),
    'move': ('<path d="M12 1.5 7.5 6H10.5V10.5H6V7.5L1.5 12 6 16.5V13.5H10.5V18H7.5L12 22.5 16.5 18H13.5V13.5H18V16.5L22.5 12 18 7.5V10.5H13.5V6H16.5Z"/>',12,12),
    'not-allowed': (ring+'<path d="M7.5 7.5 16.5 16.5" stroke-width="2.8"/>',12,12),
    'zoom-in': (lens+'<path d="M6.5 10.5h8m-4-4v8" stroke-width="2"/>',10.5,10.5),
    'zoom-out': (lens+'<path d="M6.5 10.5h8" stroke-width="2"/>',10.5,10.5),
    'grab': ('<path d="M6.8 11V5a1.8 1.8 0 0 1 3.6 0V3a1.8 1.8 0 0 1 3.6 0v2a1.8 1.8 0 0 1 3.6 0v2a1.8 1.8 0 0 1 3.6 0v9l-3 6H10L2.4 12Q1.2 9.4 3.8 9.1Q5.2 9 6.8 11Z"/>'+cuff,12,12),
    'grabbing': ('<path d="M4 10V8a2.2 2.2 0 0 1 4-1 2.3 2.3 0 0 1 4.4-.6 2.4 2.4 0 0 1 4.4.8 2.3 2.3 0 0 1 4.3 1.6V16L18 22H9l-6.8-8a2.2 2.2 0 0 1 1.8-4z"/>'+cuff,12,12),
}
for name, angle in [('ew',0),('ns',90),('nwse',45),('nesw',-45)]:
    shapes[name+'-resize'] = (f'<g transform="rotate({angle} 12 12)">{resize}</g>',12,12)
for name, symbol in {
    'help':'M16.5 5a1.6 1.6 0 1 1 2.6 1.25L18 7.2m0 2v.01',
    'copy':'M15.3 6H21M18.15 3.2V9',
    'alias':'M15.4 8.4l5-5m-4 0h4v4',
    'context-menu':'M15.5 4h5M15.5 6h5M15.5 8h5',
}.items():
    shapes[name] = (arrow+'<circle cx="18" cy="6" r="5"/>'+f'<path d="{symbol}" fill="none" stroke="{gold}"/>',4,2)

aliases={'left_ptr':'default','arrow':'default','top_left_arrow':'default','hand1':'pointer','hand2':'pointer','pointing_hand':'pointer','xterm':'text','ibeam':'text','cross':'crosshair','fleur':'move','all-scroll':'move','h_double_arrow':'ew-resize','sb_h_double_arrow':'ew-resize','v_double_arrow':'ns-resize','sb_v_double_arrow':'ns-resize','size_fdiag':'nwse-resize','size_bdiag':'nesw-resize','top_left_corner':'nwse-resize','bottom_right_corner':'nwse-resize','top_right_corner':'nesw-resize','bottom_left_corner':'nesw-resize','left_side':'ew-resize','right_side':'ew-resize','top_side':'ns-resize','bottom_side':'ns-resize','openhand':'grab','closedhand':'grabbing','crossed_circle':'not-allowed','forbidden':'not-allowed','question_arrow':'help','left_ptr_watch':'progress','watch':'wait'}
for name, names in {
    'pointer':'hand link',
    'text':'text_cursor',
    'crosshair':'tcross cross_reverse diamond_cross',
    'ew-resize':'e-resize w-resize col-resize size_hor split_h resize_left resize_right',
    'ns-resize':'n-resize s-resize row-resize size_ver split_v resize_up resize_down',
    'nwse-resize':'nw-resize se-resize',
    'nesw-resize':'ne-resize sw-resize',
    'move':'size_all dnd-move dnd_move',
    'not-allowed':'no-drop dnd-none dnd_no_drop circle',
    'copy':'dnd-copy dnd_copy',
    'alias':'dnd-link dnd_link link_arrow',
    'progress':'busy half-busy',
    'help':'whats_this',
}.items():
    aliases.update(dict.fromkeys(names.split(), name))


def spinner(name, frame):
    disc = (ring+f'<path d="M12 5a7 7 0 0 1 7 7" stroke="{gold}" stroke-width="2.6" fill="none"/>')
    disc = f'<g transform="rotate({frame*30} 12 12)">{disc}</g>'
    if name == 'progress':
        return arrow+'<g transform="translate(12 0) scale(.5)">'+disc+'</g>',4,2
    return disc,12,12


def draw(content):
    return (f'<g fill="{ink}" stroke="{paper}" stroke-width="1.45" stroke-linejoin="round" '
            f'stroke-linecap="round">{content}</g>')


with tempfile.TemporaryDirectory(prefix='saffroncore-cursors-') as folder:
    work=Path(folder)
    for name in [*shapes,'wait','progress']:
        lines=[]
        for size in sizes:
            frames=12 if name in ('wait','progress') else 1
            for frame in range(frames):
                content,x,y=spinner(name,frame) if frames>1 else shapes[name]
                svg=work/'cursor.svg';png=work/f'{name}-{size}-{frame}.png'
                svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">'+draw(content)+'</svg>')
                subprocess.run(['rsvg-convert','-w',str(size),'-h',str(size),'-o',str(png),str(svg)],check=True)
                lines.append(f'{size} {round(x*size/24)} {round(y*size/24)} {png} 70')
        config=work/'cursor.conf';config.write_text('\n'.join(lines)+'\n')
        subprocess.run(['xcursorgen',str(config),str(root/'cursors'/name)],check=True)
for alias,target in aliases.items():
    shutil.copyfile(root/'cursors'/target,root/'cursors'/alias)
