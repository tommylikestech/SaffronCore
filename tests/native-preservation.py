#!/usr/bin/python3
"""Disposable VM fixture and exact data/account checks around package upgrades."""
import hashlib
import json
from pathlib import Path
import pwd
import os
import subprocess
import sys
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
fixture=Path('/home/pilot/Documents/SaffronCore-native-QA.txt')
record=Path('/var/tmp/native-preservation.json')
if sys.argv[1] == 'record':
    fixture.parent.mkdir(parents=True,exist_ok=True)
    fixture.write_text('Personal files survive the optional native desktop migration.\n')
    account=pwd.getpwnam('pilot')
    os.chown(fixture,account.pw_uid,account.pw_gid)
    fixture.chmod(0o600)
paths=[fixture,Path('/etc/passwd'),Path('/etc/shadow'),Path('/home/pilot/.local/share/saffroncore/notes.json'),
       Path('/home/pilot/.config/wayfire.ini')]
data={'files':{str(p):{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
    'mode':p.stat().st_mode&0o777,'uid':p.stat().st_uid} for p in paths if p.exists()},
    'preferences':subprocess.check_output(['runuser','-u','pilot','--','env',
        'DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus','dconf','dump',
        '/org/gnome/shell/extensions/saffroncore/'],text=True),
    'desktop_preferences':subprocess.check_output(['runuser','-u','pilot','--','env',
        'DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus','dconf','dump',
        '/org/gnome/desktop/'],text=True)}
if sys.argv[1] == 'record':
    record.write_text(json.dumps(data,indent=2)+'\n')
else:
    assert json.loads(record.read_text()) == data, 'Account/data/preference preservation mismatch'
    print('PASS: personal fixture, existing notes, account/password hashes, ordinary Wayfire configuration where present, SaffronCore preferences and GNOME desktop preferences preserved')
