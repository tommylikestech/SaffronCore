#!/usr/bin/env python3
"""Build owned components from the shared source tree, removing them from staging."""
import argparse, json, shutil, subprocess, tempfile
from pathlib import Path
from package_notices import install_notice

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
        section=component.get('section','x11')
        breaks=component.get('breaks','saffroncore-desktop (<< 2.0.0)')
        replaces=component.get('replaces','saffroncore-desktop (<< 2.0.0)')
        (metadata/'control').write_text(f'Package: {name}\nVersion: {version}\nSection: {section}\nPriority: optional\nArchitecture: all\nMaintainer: SaffronCore Project <maintainers@saffroncore.invalid>\nDepends: '+component['depends'].format(version=version)+f'\nBreaks: {breaks}\nReplaces: {replaces}\nDescription: '+component['description']+'\n An independently packaged part of the SaffronCore desktop.\n')
        if component.get('scripts'):
            for script in (source/component['scripts']).iterdir():
                assert script.name in ('preinst','postinst','prerm','postrm') and script.is_file()
                shutil.copyfile(script,metadata/script.name)
        conffiles=sorted('/'+p.relative_to(root).as_posix() for p in (root/'etc').rglob('*') if p.is_file()) if (root/'etc').exists() else []
        if conffiles:(metadata/'conffiles').write_text('\n'.join(conffiles)+'\n')
        docs=root/'usr/share/doc'/name
        docs.mkdir(parents=True)
        install_notice(docs)
        for path in root.rglob('*'):
            if not path.is_symlink():
                executable=path.parent==metadata and path.name in ('preinst','postinst','prerm','postrm')
                program = path.parent in (root/'usr/bin', root/'usr/libexec')
                path.chmod(0o755 if path.is_dir() or program or executable else 0o644)
        subprocess.run(['dpkg-deb','--root-owner-group','--build',str(root),str(args.output/f'{name}_{version}_all.deb')],check=True)
# Exact versions keep the desktop coherent across an offline update.
text=control.read_text()
text=text.replace('Depends: ', 'Depends: '+', '.join(f'{name} (= {version})' for name,component in components.items() if not component.get('profile_only'))+', ',1)
control.write_text(text)
(args.staging/'DEBIAN/conffiles').write_text(''.join('/'+p.relative_to(args.staging).as_posix()+'\n' for p in sorted((args.staging/'etc').rglob('*')) if p.is_file()))
