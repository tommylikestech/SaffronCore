#!/usr/bin/python3
"""Real copied build configurations cannot carry GNOME into the native image."""
from pathlib import Path
import shutil, subprocess, tempfile
source=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='saffroncore-image-profiles-') as temp:
    for edition in ('native','gnome'):
        build=Path(temp)/edition
        shutil.copytree(source/'config',build/'config')
        subprocess.run(['python3',str(source/'scripts/prepare-image-profile.py'),str(build),edition],check=True)
        packages=(build/'config/package-lists/desktop.list.chroot').read_text().splitlines()
        if edition=='native':
            assert not any(name in packages for name in ('gnome-core','gnome-shell','gdm3','gnome-software-plugin-flatpak','gnome-tweaks'))
            assert {'flatpak','network-manager-applet','nm-connection-editor','mousepad',
                    'thunar','xfce4-terminal','galculator','orage'}.issubset(packages)
            assert not any(p.startswith('gnome-') or p in ('nautilus','network-manager-gnome',
                           'papers','loupe','file-roller') for p in packages)
            assert len(packages)==len(set(packages))
            assert (build/'config/preseed/saffroncore.cfg.chroot').read_text().strip().endswith('select sddm')
        else:
            assert 'gnome-core' in packages
        # Reusing the same edition is safe; crossing editions rejects cached work.
        subprocess.run(['python3',str(source/'scripts/prepare-image-profile.py'),str(build),edition],check=True)
        result=subprocess.run(['python3',str(source/'scripts/prepare-image-profile.py'),str(build),'native' if edition=='gnome' else 'gnome'],capture_output=True)
        assert result.returncode != 0
print('PASS: native/legacy package choices and cross-edition cache rejection')
