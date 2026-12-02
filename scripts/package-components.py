#!/usr/bin/env python3
"""Build owned components from the shared source tree, removing them from staging."""
import argparse, json, shutil, subprocess, tempfile
from pathlib import Path

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('staging',type=Path)
parser.add_argument('output',type=Path)
args=parser.parse_args()
source=Path(__file__).resolve().parents[1]
control=args.staging/'DEBIAN/control'
version=next(line.split(': ',1)[1] for line in control.read_text().splitlines() if line.startswith('Version: '))
components=json.loads((source/'packages/components.json').read_text())
for name, component in components.items():
    with tempfile.TemporaryDirectory(prefix=name+'-') as temp:
        root=Path(temp)
        for relative in component['paths']:
            incoming=args.staging/relative
            assert incoming.exists(), incoming
            destination=root/relative
            destination.parent.mkdir(parents=True,exist_ok=True)
            shutil.move(str(incoming),destination)
        metadata=root/'DEBIAN'
        metadata.mkdir()
        (metadata/'control').write_text(f'Package: {name}\nVersion: {version}\nSection: gnome\nPriority: optional\nArchitecture: all\nMaintainer: SaffronCore Project <maintainers@saffroncore.invalid>\nDepends: '+component['depends'].format(version=version)+'\nBreaks: saffroncore-desktop (<< 2.0.0)\nReplaces: saffroncore-desktop (<< 2.0.0)\nDescription: '+component['description']+'\n An independently packaged part of the SaffronCore desktop.\n')
        docs=root/'usr/share/doc'/name
        docs.mkdir(parents=True)
        shutil.copy(source/'LICENSE',docs/'copyright')
        for path in root.rglob('*'):
            if not path.is_symlink():
                path.chmod(0o755 if path.is_dir() or 'usr/bin/' in path.as_posix() else 0o644)
        subprocess.run(['dpkg-deb','--root-owner-group','--build',str(root),str(args.output/f'{name}_{version}_all.deb')],check=True)
# Exact versions keep the desktop coherent across an offline update.
text=control.read_text()
text=text.replace('Depends: ', 'Depends: '+', '.join(f'{name} (= {version})' for name in components)+', ',1)
control.write_text(text)
