#!/usr/bin/env python3
"""Original 16px status symbols with consistent round strokes and readable states."""
from pathlib import Path

root=Path(__file__).resolve().parents[1]/'packages/saffroncore-desktop/root/usr/share/icons/SaffronCore'
icons=root/'scalable/status';icons.mkdir(parents=True,exist_ok=True)
def write(name,body):
    (icons/(name+'-symbolic.svg')).write_text('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16"><g fill="none" stroke="#bebebe" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'+body+'</g></svg>\n')

speaker='<path d="M2 6h3l3-3v10l-3-3H2z"/>'
for suffix,waves in [('muted','<path d="m11 6 3 4m0-4-3 4"/>'),('low','<path d="M10.5 6a3 3 0 0 1 0 4"/>'),('medium','<path d="M10.5 5a4 4 0 0 1 0 6"/>'),('high','<path d="M10 6a3 3 0 0 1 0 4m2-6a6 6 0 0 1 0 8"/>'),('overamplified','<path d="M11 4v5m0 3v.1"/>')]:
    write('audio-volume-'+suffix,speaker+waves)
for suffix,n in [('none',0),('weak',1),('ok',2),('good',2),('excellent',3)]:
    arcs=['<path d="M5.8 9.6a3.1 3.1 0 0 1 4.4 0"/>','<path d="M3.6 7.4a6.2 6.2 0 0 1 8.8 0"/>','<path d="M1.4 5.2a9.3 9.3 0 0 1 13.2 0"/>']
    write('network-wireless-signal-'+suffix,'<circle cx="8" cy="12" r=".7" fill="#bebebe"/>'+''.join(arcs[:n]))
write('network-wireless-offline','<path d="M2 5a9 9 0 0 1 12 0M5 8a4.5 4.5 0 0 1 6 0m-8 5L13 3"/><circle cx="8" cy="12" r=".5"/>')
for level in range(0,101,10):
    outline='<rect x="1" y="4.5" width="12" height="7" rx="2"/><path d="M15 7v2"/>'
    fill=f'<rect x="3" y="6.5" width="{8*level/100:.1f}" height="3" rx=".6" fill="#bebebe" stroke="none"/>' if level else ''
    write(f'battery-level-{level}',outline+fill)
    write(f'battery-level-{level}-charging',outline+'<path d="m8.5 3-4 5.5H8L6.5 13" stroke-width="1.5"/>')
write('battery-level-100-charged','<rect x="1" y="4.5" width="12" height="7" rx="2"/><path d="M15 7v2m-11 .5 2 2 4-4"/>')
write('battery-missing','<rect x="1" y="4.5" width="12" height="7" rx="2"/><path d="M15 7v2M5 6.5l4 3m0-3-4 3"/>')
