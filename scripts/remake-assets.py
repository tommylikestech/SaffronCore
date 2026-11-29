#!/usr/bin/env python3
"""Generate SaffronCore Version One's original minimal landscape artwork."""
from pathlib import Path
root = Path(__file__).resolve().parents[1] / 'packages/saffroncore-desktop/root/usr/share'
for name, bg, disk, shade in [('paper', '#eeeae4', '#efcfa9', '#d5c6b7'), ('cloud', '#e7ecee', '#c6d7de', '#bbc6ce'), ('night', '#171a1c', '#6c6458', '#222a30')]:
    (root / 'backgrounds/saffroncore' / (name + '.svg')).write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="3840" height="2160" viewBox="0 0 3840 2160">
<defs><linearGradient id="sphere" x2=".8" y2="1"><stop stop-color="{disk}"/><stop offset="1" stop-color="{bg}"/></linearGradient><linearGradient id="land" x2="0" y2="1"><stop stop-color="{shade}"/><stop offset="1" stop-color="{bg}"/></linearGradient></defs>
<path fill="{bg}" d="M0 0h3840v2160H0z"/><circle cx="2790" cy="880" r="520" fill="url(#sphere)"/>
<path d="M0 1730Q900 1470 1920 1690T3840 1560V2160H0Z" fill="url(#land)" opacity=".55"/>
<path d="M0 1900Q1190 1610 2460 1830T3840 1770V2160H0Z" fill="{bg}" opacity=".7"/></svg>\n''')
