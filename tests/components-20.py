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
                if member.name=='./usr/libexec/saffroncore-android-setup':
                    assert member.isfile() and member.uid == 0 and member.mode == 0o755, member
    assert owners['./usr/libexec/saffroncore-android-setup']=='saffroncore-home'
    assert owners['./usr/share/applications/org.saffroncore.Android.desktop']=='saffroncore-home'
    assert owners['./usr/share/applications/org.saffroncore.Vault.desktop']=='saffroncore-home'
    assert owners['./usr/share/applications/org.saffroncore.Monitor.desktop']=='saffroncore-home'
    assert owners['./usr/share/saffroncore/monitor.py']=='saffroncore-home'
    assert owners['./usr/share/dbus-1/services/org.saffroncore.Android.service']=='saffroncore-home'
    assert owners['./usr/bin/saffroncore-android-apps']=='saffroncore-home'
    assert owners['./usr/share/saffroncore/welcome.py']=='saffroncore-home'
    assert owners['./usr/share/saffroncore/notes.py']=='saffroncore-notes'
    assert owners['./usr/share/gnome-shell/extensions/saffroncore@saffroncore.local/extension.js']=='saffroncore-gnome-session'
    assert owners['./usr/share/glib-2.0/schemas/org.gnome.shell.extensions.saffroncore.gschema.xml']=='saffroncore-core'
    assert owners['./usr/share/glib-2.0/schemas/org.saffroncore.desktop.gschema.xml']=='saffroncore-core'
    assert owners['./usr/share/saffroncore/desktop_settings.py']=='saffroncore-core'
    assert owners['./usr/share/saffroncore/compass.py']=='saffroncore-shell'
    for name in ('saffroncore-core','saffroncore-shell','saffroncore-home','saffroncore-desktop'):
        dependencies=subprocess.check_output(['dpkg-deb','-f',str(artifacts/f'{name}_{version}_all.deb'),'Depends'],text=True)
        assert not any(token in dependencies for token in ('gnome-shell','gnome-control-center','gdm3','saffroncore-gnome-session')),dependencies
    extracted=root/'recovery'
    subprocess.run(['dpkg-deb','-x',str(artifacts/f'saffroncore-recovery-update_{version}_all.deb'),str(extracted)],check=True)
    loader=importlib.machinery.SourceFileLoader('offline',str(source/'packages/saffroncore-recovery-update/root/usr/libexec/saffroncore-offline-update'))
    spec=importlib.util.spec_from_loader(loader.name,loader)
    offline=importlib.util.module_from_spec(spec);loader.exec_module(offline)
    offline.DATA=extracted/'usr/share/saffroncore-recovery-update'
    desktop=offline.DATA/'saffroncore-desktop.deb'
    meta=offline.verify(desktop)
    assert len(meta['components']) in (5,11)
    def selected(installed):
        with patch.object(offline, 'installed_package', side_effect=lambda name:name in installed):
            return {part['name'] for part in offline.selected_components(meta)}
    assert selected(set()) == set(offline.COMMON_COMPONENTS)
    assert selected({'gnome-shell'}) == set(offline.COMPONENTS if meta['migration'] else offline.LEGACY_COMPONENTS)
    # APT's simulation can reorder archives. The real offline dpkg invocation
    # cannot unpack new Core while a pre-split Shell is still configured.
    with patch.object(offline, 'installed_package', side_effect=lambda name: name == 'gnome-shell'), patch.object(offline, 'inventory', return_value=set()), patch.object(offline, 'command', return_value='installed 999.0'):
        order = [Path(path).stem for path in offline.payload_paths(desktop, meta)]
        assert order.index('saffroncore-shell') < order.index('saffroncore-core'), order
        assert order.index('saffroncore-desktop') < order.index('saffroncore-gnome-session'), order
    if len(meta['components']) == 11:
        native={'saffroncore-native-session','saffroncore-wayfire-security','saffroncore-lockscreen'}
        assert selected({'saffroncore-native-session'}) == set(offline.COMMON_COMPONENTS)|native
        profile=native|{'saffroncore-native-desktop','saffroncore-greeter-theme','saffroncore-greeter-recovery'}
        assert selected(profile) == set(offline.COMMON_COMPONENTS)|profile
        assert 'saffroncore-gnome-session' not in selected(profile)
        if meta['migration']:
            for extra, expected in [(set(), False), ({'gnome-calculator','gnome-keyring'},False),
                                    ({'gnome-shell-common'},True), ({'xdg-desktop-portal-gnome'},True)]:
                with patch.object(offline, 'inventory', return_value=profile | extra):
                    assert offline.migrating(meta) == expected
            try:
                offline.check_removals('Remv gnome-tour\nRemv keep-my-app', {'gnome-tour'})
            except RuntimeError:
                pass
            else:
                raise AssertionError('Unexpected removal accepted')
        assert selected(profile|{'saffroncore-gnome-session'}) == set(offline.COMPONENTS)
    else:
        try: selected({'saffroncore-native-session'})
        except RuntimeError: pass
        else: raise AssertionError('Legacy-only bundle accepted for a native session')
    if meta['migration']:
        assert {x['name'] for x in meta['migration']} >= {'sddm', 'wayfire', 'weston', 'swaylock'}
        assert offline.check_removals('Remv gdm3', {'gdm3'}) == ['gdm3']
        for plan in ('Remv firefox-esr', 'Remv gdm3\\nRemv network-manager', 'Purg gdm3', 'Inst bash', ''):
            try: offline.check_removals(plan, {'gdm3'})
            except RuntimeError: pass
            else: raise AssertionError('Unsafe desktop removal allowed')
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
        with patch.object(offline, 'installed_package', return_value=False), patch.object(offline, 'inventory', return_value=set()), patch.object(offline, 'command', return_value=status):
            assert bundled.issubset(offline.payload_paths(desktop, meta)) == expected, status
    versions = {part['name']: part['version'] for part in meta['dependencies']}
    with patch.object(offline, 'installed_package', return_value=False), patch.object(offline, 'inventory', return_value=set()), patch.object(offline, 'command', side_effect=lambda args, **_: 'installed ' + versions[args[-1]]):
        assert bundled.isdisjoint(offline.payload_paths(desktop, meta))
print('PASS: disjoint ownership; verified bundle; corrupt or unsafe payloads rejected; existing equal/newer dependencies are retained')
