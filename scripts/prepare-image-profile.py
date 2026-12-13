#!/usr/bin/python3
"""Select packages in a copied live-build configuration, never the host OS."""
import argparse
from pathlib import Path

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('build',type=Path)
parser.add_argument('edition',choices=('native','gnome'))
args=parser.parse_args()
build=args.build.resolve()
source=Path(__file__).resolve().parents[1]
assert build!=source and not build.is_relative_to(source), 'Use a separate build directory'
config=build/'config'
assert (config/'package-lists/desktop.list.chroot').is_file()
marker=build/'.saffroncore-edition'
if marker.exists():
    assert marker.read_text().strip()==args.edition, 'Use separate live-build directories for native and GNOME images'
elif (build/'chroot').exists():
    raise SystemExit('Refusing an unlabelled cached chroot. Use a fresh dedicated build directory.')
marker.write_text(args.edition+'\n')
if args.edition=='native':
    packages=config/'package-lists/desktop.list.chroot'
    excluded={'gnome-core','gnome-shell','gnome-session','gdm3','gnome-control-center',
        'gnome-software','gnome-software-plugin-flatpak','gnome-tweaks',
        'gnome-shell-extension-dashtodock','gnome-shell-extension-blur-my-shell',
        'gnome-shell-extension-appindicator','gnome-shell-extension-prefs'}
    packages.write_text('\n'.join(line for line in packages.read_text().splitlines() if line.strip() not in excluded)+'\n')
    (config/'preseed/saffroncore.cfg.chroot').write_text('sddm shared/default-x-display-manager select sddm\n')
print('Prepared',args.edition,'configuration in',build)
