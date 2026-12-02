#!/usr/bin/env python3
"""Check built package ownership and reject corrupt/incomplete offline components."""
import copy, hashlib, importlib.machinery, importlib.util, json, os, shutil, subprocess, sys, tarfile, tempfile
from pathlib import Path
from unittest.mock import patch
source=Path(__file__).resolve().parents[1]
artifacts=Path(sys.argv[1]).resolve()
version=(source/'VERSION').read_text().strip()
components=json.loads((source/'packages/components.json').read_text())
with tempfile.TemporaryDirectory() as temp:
    root=Path(temp)
    owners={}
    for name in ['saffroncore-desktop', *components]:
        package=artifacts/f'{name}_{version}_all.deb'
        archive=root/(name+'.tar')
        with archive.open('wb') as stream:
            subprocess.run(['dpkg-deb','--fsys-tarfile',str(package)],stdout=stream,check=True)
        with tarfile.open(archive) as stream:
            for member in stream:
                if member.isdir(): continue
                assert member.name not in owners, (member.name, owners.get(member.name), name)
                owners[member.name]=name
    assert owners['./usr/share/saffroncore/welcome.py']=='saffroncore-home'
    assert owners['./usr/share/saffroncore/notes.py']=='saffroncore-notes'
    assert owners['./usr/share/gnome-shell/extensions/saffroncore@saffroncore.local/extension.js']=='saffroncore-shell'
    extracted=root/'recovery'
    subprocess.run(['dpkg-deb','-x',str(artifacts/f'saffroncore-recovery-update_{version}_all.deb'),str(extracted)],check=True)
    loader=importlib.machinery.SourceFileLoader('offline',str(source/'packages/saffroncore-recovery-update/root/usr/libexec/saffroncore-offline-update'))
    spec=importlib.util.spec_from_loader(loader.name,loader)
    offline=importlib.util.module_from_spec(spec);loader.exec_module(offline)
    offline.DATA=extracted/'usr/share/saffroncore-recovery-update'
    desktop=offline.DATA/'saffroncore-desktop.deb'
    meta=offline.verify(desktop)
    assert len(meta['components'])==4
    def rejected():
        try: offline.verify(desktop)
        except (RuntimeError, FileNotFoundError): return
        raise AssertionError('Damaged or unsafe component was accepted')
    target=offline.DATA/'saffroncore-home.deb'
    original=target.read_bytes()
    target.write_bytes(original[:-1]+bytes([original[-1]^1])); rejected()
    target.unlink(); rejected()
    target.symlink_to(desktop); rejected(); target.unlink()
    os.mkfifo(target); rejected(); target.unlink()
    target.write_bytes(original)
    manifest=offline.DATA/'payload.json'
    changed=copy.deepcopy(meta);changed['components'][0]['filename']='../../outside.deb'
    manifest.write_text(json.dumps(changed));rejected()
    changed=copy.deepcopy(meta);changed['components'].pop()
    manifest.write_text(json.dumps(changed));rejected()
    manifest.write_text(json.dumps(meta));offline.verify(desktop)
    assert len(meta['dependencies'])==2
    target=offline.DATA/'fastfetch.deb';original=target.read_bytes()
    target.write_bytes(b'damaged');rejected();target.write_bytes(original)
    changed=copy.deepcopy(meta);changed['dependencies'][0]['filename']='../outside.deb'
    manifest.write_text(json.dumps(changed));rejected()
    changed=copy.deepcopy(meta);changed['dependencies'].pop()
    manifest.write_text(json.dumps(changed));rejected()
    manifest.write_text(json.dumps(meta));offline.verify(desktop)
    bundled = {str(offline.DATA / part['filename']) for part in meta['dependencies']}
    for status, expected in [('installed 999.0', False), ('installed 0', True), ('not-installed', True)]:
        with patch.object(offline, 'command', return_value=status):
            assert bundled.issubset(offline.payload_paths(desktop, meta)) == expected, status
    versions = {part['name']: part['version'] for part in meta['dependencies']}
    with patch.object(offline, 'command', side_effect=lambda args, **_: 'installed ' + versions[args[-1]]):
        assert bundled.isdisjoint(offline.payload_paths(desktop, meta))
print('PASS: disjoint ownership; verified bundle; corrupt or unsafe payloads rejected; existing equal/newer dependencies are retained')
