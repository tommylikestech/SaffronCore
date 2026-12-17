#!/usr/bin/env python3
"""Original SaffronCore vector artwork; no vendor logos or downloaded icon packs."""
from pathlib import Path
import math
import random

share = Path(__file__).resolve().parents[1] / 'packages/saffroncore-desktop/root/usr/share'
icons = share / 'icons/SaffronCore/scalable/apps'
icons.mkdir(parents=True, exist_ok=True)
(icons.parent.parent / 'index.theme').write_text('''[Icon Theme]
Name=SaffronCore
Comment=Original rounded SaffronCore application icons
Inherits=Papirus,Adwaita,hicolor
Directories=scalable/apps,scalable/status

[scalable/status]
Size=16
MinSize=8
MaxSize=64
Type=Scalable
Context=Status

[scalable/apps]
Size=64
MinSize=16
MaxSize=512
Type=Scalable
Context=Applications
''')
glyphs = {
 'files': '<path d="M13 22q0-5 5-5h10l5 6h13q5 0 5 5v18q0 5-5 5H18q-5 0-5-5z" fill="white" opacity=".93"/><path d="M14 29h36" stroke="#e0a328" stroke-width="3"/>',
 'browser': '<circle cx="32" cy="32" r="20" fill="none" stroke="white" stroke-width="2.7"/><ellipse cx="32" cy="32" rx="10" ry="20" fill="none" stroke="white" stroke-width="2"/><path d="M13 26h38M13 38h38" stroke="white" stroke-width="2"/><path d="m42 18 6 14-15 11 5-15z" fill="#d9f3ff"/>',
 'calendar': '<rect x="13" y="15" width="38" height="38" rx="9" fill="white"/><path d="M13 25v-3q0-7 8-7h22q8 0 8 7v3" fill="#ff7878"/><path d="M23 12v9m18-9v9" stroke="#fff" stroke-width="3" stroke-linecap="round"/><text x="32" y="46" text-anchor="middle" font-family="sans-serif" font-size="23" font-weight="600" fill="#333c55">12</text>',
 'settings': '<g fill="none" stroke="white" stroke-width="4"><circle cx="32" cy="32" r="14"/><circle cx="32" cy="32" r="5"/></g>' + ''.join(f'<path d="M32 10v7" stroke="white" stroke-width="5" stroke-linecap="round" transform="rotate({a} 32 32)"/>' for a in range(0,360,45)),
 'store': '<path d="M16 23h32l3 28H13z" fill="white"/><path d="M24 25v-7a8 8 0 0 1 16 0v7" fill="none" stroke="white" stroke-width="3"/><path d="m25 39 5 5 10-12" stroke="#ea6686" stroke-width="3" fill="none" stroke-linecap="round"/>',
 'notes': '<rect x="16" y="12" width="34" height="42" rx="8" fill="white"/><path d="M24 24h18M24 32h18M24 40h11" stroke="#d9b356" stroke-width="3" stroke-linecap="round"/><path d="m40 44 4 5 11-15-4-4z" fill="#7456d0"/>',
 'terminal': '<rect x="11" y="16" width="42" height="34" rx="8" fill="#192333"/><path d="m21 27 7 6-7 6m13 1h10" stroke="white" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="none"/>',
 'clock': '<circle cx="32" cy="32" r="21" fill="white"/><path d="M32 18v14l10 6" stroke="#4c5476" stroke-width="3" stroke-linecap="round" fill="none"/><circle cx="32" cy="32" r="2.5" fill="#f48b67"/>',
 'music': '<path d="M28 43V19l22-5v24M28 26l22-5" stroke="white" stroke-width="4" stroke-linejoin="round" fill="none"/><ellipse cx="21" cy="44" rx="8" ry="6" fill="white"/><ellipse cx="43" cy="39" rx="8" ry="6" fill="white"/>',
 'photos': ''.join(f'<ellipse cx="32" cy="23" rx="8" ry="13" transform="rotate({a} 32 32)" fill="{c}" opacity=".85"/>' for a,c in zip(range(0,360,60),['#ff7489','#ffb45d','#f5d865','#91d19a','#70c9e7','#ad93f3'])),
 'video': '<rect x="12" y="15" width="40" height="35" rx="10" fill="white"/><path d="m28 24 13 9-13 9z" fill="#b079e1"/>',
 'calculator': '<rect x="16" y="11" width="32" height="43" rx="8" fill="white"/><rect x="21" y="17" width="22" height="9" rx="3" fill="#c4d9ed"/><path d="M22 34h7m-3.5-3.5v7m10-3.5h7m-20 10h7m10-3v6m-3-3h6" stroke="#658bac" stroke-width="2.3"/>',
 'monitor': '<path d="M13 18h38v26H13z" fill="none" stroke="white" stroke-width="3" stroke-linejoin="round"/><path d="M26 51h12m-6-7v7M17 33h7l5-10 7 17 5-8h7" stroke="white" stroke-width="2.5" fill="none" stroke-linecap="round"/>',
 'mail': '<rect x="11" y="17" width="42" height="32" rx="8" fill="white"/><path d="m13 22 19 14 19-14" fill="none" stroke="#78a9ed" stroke-width="3"/>',
 'document': '<path d="M18 11h20l10 10v32H18z" fill="white"/><path d="M38 11v12h10M24 31h17M24 38h17M24 45h12" fill="none" stroke="#78b7e6" stroke-width="2.5"/>',
 'sheet': '<rect x="14" y="13" width="36" height="40" rx="7" fill="white"/><path d="M22 23h20M22 32h20M22 41h20M28 22v24" stroke="#6db496" stroke-width="2.5"/>',
 'slides': '<rect x="12" y="15" width="40" height="31" rx="6" fill="white"/><path d="M32 46v8m-9 0h18" stroke="white" stroke-width="3"/><path d="M20 36v-9m8 9V23m8 13V20m8 16V28" stroke="#eea26b" stroke-width="4"/>',
 'weather': '<circle cx="25" cy="26" r="12" fill="#ffda70"/><path d="M21 47a9 9 0 1 1 0-18 12 12 0 0 1 23 3 8 8 0 0 1 0 15z" fill="white"/>',
 'library': ''.join(f'<rect x="{x}" y="{y}" width="15" height="15" rx="5" fill="white" opacity="{o}"/>' for x,y,o in [(14,14,1),(35,14,.8),(14,35,.8),(35,35,1)]),
 'update': '<path d="M48 27a17 17 0 0 0-29-8l-5 6m0-12v12h12M16 37a17 17 0 0 0 29 8l5-6m0 12V39H38" stroke="white" stroke-width="3.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>',
 'release-update': '<path d="M32 32C12 31 17 14 32 20c15-6 20 11 0 12Zm0 0c20 0 15 17 0 11-15 6-20-11 0-11Z" fill="#fff6e9"/><path d="M14 33a18 18 0 0 1 30-14m-7-1h9v-9M50 32a18 18 0 0 1-30 14m7 1h-9v9" stroke="white" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" fill="none"/>',
 'package-updates': '<path d="m13 25 12-7 12 7v15l-12 7-12-7z" fill="#fff" opacity=".96"/><path d="m13 25 12 7 12-7m-12 7v15" fill="none" stroke="#579e9e" stroke-width="2"/><path d="m32 18 10-6 10 6v13l-10 6-5-3V25z" fill="#d7fff1"/><path d="m36 20 6 4 10-6m-10 6v11" stroke="#579e9e" stroke-width="2" fill="none"/><circle cx="46" cy="46" r="12" fill="#284e69"/><path d="M46 52V40m-5 5 5-5 5 5" fill="none" stroke="white" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>',
 'ask': '<circle cx="29" cy="28" r="13" fill="none" stroke="white" stroke-width="4"/><path d="m39 38 11 12M29 22v12m-6-6h12" stroke="white" stroke-width="4" stroke-linecap="round"/>',
 'saffroncore': '<path d="M32 33C4 32 13 5 32 14c19-9 28 18 0 19Z" fill="#fff5dc"/><path d="M32 33c28 0 19 27 0 18-19 9-28-18 0-18Z" fill="#fff5dc" opacity=".8"/><circle cx="32" cy="32" r="5" fill="#cf705c"/>',
}
sets = [
 ('files','#ffd360','#e4ac32',['org.xfce.thunar','org.gnome.Nautilus','system-file-manager']),
 ('browser','#64c7ff','#4265eb',['firefox-esr','firefox','org.gnome.Epiphany']),
 ('calendar','#ff978a','#ef656f',['org.gnome.Calendar','org.xfce.orage']),
 ('settings','#acb7cc','#65758e',['org.gnome.Settings','preferences-system']),
 ('store','#ff9cba','#e86c9b',['org.gnome.Software']),
 ('notes','#ffe38f','#eeb95d',['saffroncore-notes','org.xfce.mousepad','org.gnome.TextEditor','org.gnome.gedit']),
 ('terminal','#9eafbf','#61758b',['org.xfce.terminal','org.gnome.Console','org.gnome.Terminal']),
 ('clock','#a4bfff','#678be3',['saffroncore-clock','org.gnome.clocks','org.gnome.Clocks']),
 ('music','#f48bce','#b869dc',['org.gnome.Music','rhythmbox']),
 ('photos','#f9f6f2','#e2e4f0',['org.xfce.ristretto','org.gnome.Loupe','org.gnome.eog','org.gnome.Photos','shotwell']),
 ('video','#c4a2ff','#8a67da',['mpv','org.gnome.Totem']),
 ('calculator','#91c6e7','#6c9dbd',['org.gnome.Calculator','galculator']),
 ('monitor','#83d8de','#48a9b9',['org.gnome.SystemMonitor','saffroncore-monitor']),
 ('mail','#82bfff','#527fe9',['org.gnome.Geary','thunderbird']),
 ('document','#80baf0','#508bcc',['libreoffice-writer','org.libreoffice.LibreOffice.writer','org.gnome.Evince','org.gnome.Papers','qpdfview']),
 ('sheet','#8fceaf','#51a28b',['libreoffice-calc','org.libreoffice.LibreOffice.calc']),
 ('slides','#f7bf88','#e38e64',['libreoffice-impress','org.libreoffice.LibreOffice.impress']),
 ('weather','#8ec7fa','#659be5',['org.gnome.Weather']),
 ('library','#a6a0ff','#6a6bdd',['saffroncore-library','view-app-grid']),
 ('update','#93dbc9','#4daf9b',['saffroncore-update']),
 ('release-update','#ffcc91','#e08b78',['saffroncore-release-update']),
 ('package-updates','#9ae5d2','#69a9ca',['saffroncore-package-updates']),
 ('ask','#c7b6ff','#8673d9',['saffroncore-compass']),
 ('saffroncore','#ffc698','#e38d76',['saffroncore']),
]
for glyph, top, bottom, names in sets:
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><defs><linearGradient id="b" x2="0" y2="1"><stop stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient></defs><rect x="3" y="4" width="58" height="58" rx="17" fill="#080d22" opacity=".14"/><rect x="3" y="2" width="58" height="58" rx="17" fill="url(#b)"/><rect x="3.5" y="2.5" width="57" height="57" rx="16.5" fill="none" stroke="white" stroke-opacity=".22"/>{glyphs[glyph]}</svg>\n'''
    for name in names:
        (icons / (name + '.svg')).write_text(svg)
    # SaffronCore launchers also work when users choose another icon theme.
    for name in names:
        if name.startswith('saffroncore'):
            (share / 'icons/hicolor/scalable/apps' / (name + '.svg')).write_text(svg)

rng = random.Random(71)
stars = []
for _ in range(1150):
    angle = rng.uniform(math.pi, 2 * math.pi)
    radius = math.sqrt(rng.uniform(.6, 1)) * 1360
    x, y = 1390 + math.cos(angle)*radius, 2180 + math.sin(angle)*radius
    stars.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rng.uniform(.6,2.4):.1f}" opacity="{rng.uniform(.12,.55):.2f}"/>')
wallpaper = f'''<svg xmlns="http://www.w3.org/2000/svg" width="3840" height="2160" viewBox="0 0 3840 2160">
<defs>
<radialGradient id="space" cx=".32" cy=".62" r=".8"><stop stop-color="#1c2851"/><stop offset=".6" stop-color="#0d142c"/><stop offset="1" stop-color="#080d1c"/></radialGradient>
<radialGradient id="halo"><stop offset=".76" stop-color="#415ac4" stop-opacity="0"/><stop offset=".87" stop-color="#91a5ff" stop-opacity=".16"/><stop offset=".91" stop-color="#d6dfff" stop-opacity=".48"/><stop offset=".945" stop-color="#9eacff" stop-opacity=".07"/><stop offset="1" stop-color="#738bff" stop-opacity="0"/></radialGradient>
<radialGradient id="planet" cx=".42" cy=".05" r=".9"><stop stop-color="#8d9ceb"/><stop offset=".12" stop-color="#465fc2"/><stop offset=".48" stop-color="#1c2b72"/><stop offset="1" stop-color="#0a1026"/></radialGradient>
<linearGradient id="rim"><stop stop-color="#6985d9"/><stop offset=".45" stop-color="#eef0ff"/><stop offset=".7" stop-color="#dfb7d6"/><stop offset="1" stop-color="#6673be" stop-opacity="0"/></linearGradient>
<radialGradient id="moon" cx=".3" cy=".2"><stop stop-color="#ffe5cf"/><stop offset=".6" stop-color="#d9adad"/><stop offset="1" stop-color="#6a6486"/></radialGradient>
</defs>
<path fill="url(#space)" d="M0 0h3840v2160H0z"/>
<circle cx="1390" cy="2180" r="1508" fill="url(#halo)"/>
<circle cx="1390" cy="2180" r="1360" fill="url(#planet)" stroke="url(#rim)" stroke-width="3"/>
<g fill="#c4cfff">{''.join(stars)}</g>
<circle cx="2510" cy="540" r="94" fill="url(#moon)"/>
<ellipse cx="1460" cy="2010" rx="2050" ry="440" fill="none" stroke="#b1b6ed" stroke-width="1.2" opacity=".16" transform="rotate(-19 1460 2010)"/>
</svg>\n'''
(share / 'backgrounds/saffroncore/orbit.svg').write_text(wallpaper)
print('Generated original SaffronCore icons and Orbit wallpaper')
