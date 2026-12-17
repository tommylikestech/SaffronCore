#!/usr/bin/python3
"""Post-switch smoke check on the stock QEMU fixture with default MIME choices."""
import os
from pathlib import Path
import subprocess
from gi.repository import Gio

assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
assert os.geteuid() and os.environ['XDG_SESSION_DESKTOP'] == 'saffroncore-native'
apps = {a.get_id():a for a in Gio.AppInfo.get_all() if a.get_id() and a.should_show()}
assert not [entry for entry in apps if entry.startswith('org.gnome.')]
for ident in ('org.saffroncore.Monitor', 'org.saffroncore.Android', 'org.saffroncore.Clock',
              'org.saffroncore.Welcome', 'org.saffroncore.Vault', 'org.xfce.mousepad',
              'thunar', 'org.xfce.orage', 'xfce4-terminal', 'galculator'):
    assert ident+'.desktop' in apps, ident
for mime, ident in {'inode/directory':'thunar', 'image/jpeg':'org.xfce.ristretto',
                    'image/png':'org.xfce.ristretto', 'text/plain':'org.xfce.mousepad',
                    'application/pdf':'qpdfview', 'application/zip':'xarchiver',
                    'application/vnd.android.package-archive':'org.saffroncore.Android',
                    'application/vnd.debian.binary-package':'org.saffroncore.PackageInstaller'}.items():
    app = Gio.AppInfo.get_default_for_type(mime, False)
    assert app and app.get_id() == ident+'.desktop', (mime, app and app.get_id())

env = Gio.Settings.new('org.gnome.desktop.interface')
theme, size = env.get_string('cursor-theme'), str(env.get_int('cursor-size'))
assert (theme, size) == (os.environ['XCURSOR_THEME'], os.environ['XCURSOR_SIZE'])
resources = subprocess.check_output(['xrdb','-query'], text=True).splitlines()
assert any(line.split() == ['Xcursor.theme:',theme] for line in resources)
assert any(line.split() == ['Xcursor.size:',size] for line in resources)
print('PASS app visibility, MIME defaults, launch environment and XWayland resources')
