#!/usr/bin/env python3
"""Generate derived artwork from SaffronCore's original, editable SVG sources."""
import pathlib
import subprocess

root = pathlib.Path(__file__).resolve().parents[1]
share = root / 'packages/saffroncore-desktop/root/usr/share'
subprocess.run(['python3', str(root / 'scripts/signature-assets.py')], check=True)
subprocess.run(['python3', str(root / 'scripts/status-assets.py')], check=True)
subprocess.run(['python3', str(root / 'scripts/cursor-assets.py')], check=True)
wallpapers = share / 'backgrounds/saffroncore'
dark = (wallpapers / 'solstice.svg').read_text()
light = dark
for original, replacement in {
    '#111019': '#f5ebdf', '#362438': '#dfc8ba', '#784755': '#d4a491',
    '#512c47': '#a87b80', '#392238': '#865d73', '#44263b': '#956575',
}.items():
    light = light.replace(original, replacement)
(wallpapers / 'daybreak.svg').write_text(light)
cinder = dark
for original, replacement in {'#111019': '#0b0f13', '#362438': '#202a30', '#784755': '#47595b', '#bd795e': '#8f7e6f', '#edb37e': '#c3b298', '#ffe0aa': '#ede1c8', '#512c47': '#283b43', '#392238': '#162a32', '#8d4f51': '#4c6267', '#df9b6e': '#a79c84', '#b36c58': '#65777b', '#44263b': '#23343f'}.items():
    cinder = cinder.replace(original, replacement)
(wallpapers / 'cinder.svg').write_text(cinder)
branding = root / 'packages/saffroncore-desktop/root/etc/calamares/branding/saffroncore'
branding.mkdir(parents=True, exist_ok=True)
plymouth = share / 'plymouth/themes/saffroncore'
plymouth.mkdir(parents=True, exist_ok=True)
for destination, width, height, source in [
    (branding / 'welcome.png', 1200, 675, wallpapers / 'orbit.svg'),
    (branding / 'logo.png', 128, 128, share / 'icons/hicolor/scalable/apps/saffroncore.svg'),
    (plymouth / 'logo.png', 96, 96, share / 'icons/hicolor/scalable/apps/saffroncore.svg'),
    (share / 'saffroncore/wordmark.png', 380, 64, share / 'saffroncore/wordmark.svg'),
    (wallpapers / 'boot.png', 1280, 800, wallpapers / 'orbit.svg'),
]:
    subprocess.run(['rsvg-convert', '-w', str(width), '-h', str(height), '-o', str(destination), str(source)], check=True)
