#!/usr/bin/python3
"""Real GSettings/dconf migration checks, isolated from the caller's preferences."""
from pathlib import Path
import argparse, os, shutil, subprocess, tempfile

parser=argparse.ArgumentParser()
parser.add_argument('--source',type=Path)
args=parser.parse_args()
for tool in ('dconf','dbus-run-session','glib-compile-schemas'):
    if not shutil.which(tool):parser.error('Test dependency missing: '+tool)
base=args.source if args.source else Path('/usr/share/saffroncore')
schema=(args.source.parent/'glib-2.0/schemas/org.saffroncore.desktop.gschema.xml'
        if args.source else Path('/usr/share/glib-2.0/schemas/org.saffroncore.desktop.gschema.xml'))
with tempfile.TemporaryDirectory(prefix='saffroncore-pins-') as folder:
    root=Path(folder);schemas=root/'schemas';schemas.mkdir()
    shutil.copy2(schema,schemas/schema.name)
    subprocess.run(['glib-compile-schemas','--strict',str(schemas)],check=True)
    env=dict(os.environ,GSETTINGS_SCHEMA_DIR=str(schemas),PYTHONPATH=str(base),
             XDG_DATA_DIRS=str(root/'empty'),XDG_CONFIG_HOME=str(root/'config'),
             GSETTINGS_BACKEND='memory')
    subprocess.run(['python3','-c',"""
from gi.repository import Gio
from desktop_settings import pinned_settings, desktop_app
assert desktop_app('org.saffroncore.NotInstalledQA.desktop') is None
assert desktop_app('../unsafe.desktop') is None
assert Gio.SettingsSchemaSource.get_default().lookup('org.gnome.shell',True) is None
s=pinned_settings(native=True)
assert s.get_strv('favorite-apps')[0]=='org.saffroncore.Welcome.desktop'
s.set_strv('favorite-apps',[])
assert pinned_settings(native=True).get_strv('favorite-apps')==[]
print('PASS: no GNOME Shell schema needed; explicit empty pins survive repeated access')
"""],env=env,check=True)
    subprocess.run(['python3','-c',"""
from gi.repository import Gio
from desktop_settings import pinned_settings
s=Gio.Settings.new('org.saffroncore.desktop');s.set_strv('favorite-apps',['custom.desktop'])
assert pinned_settings(native=True).get_strv('favorite-apps')==['custom.desktop']
print('PASS: preconfigured native pins are not overwritten')
"""],env=env,check=True)
    profile=root/'dconf-profile';profile.write_text('user-db:user\n')
    services=root/'empty/dbus-1/services';services.mkdir(parents=True)
    shutil.copy2('/usr/share/dbus-1/services/ca.desrt.dconf.service',services)
    env.update(GSETTINGS_BACKEND='dconf',DCONF_PROFILE=str(profile))
    subprocess.run(['dbus-run-session','--','python3','-c',"""
import subprocess
from gi.repository import Gio
from desktop_settings import pinned_settings
assert Gio.SettingsSchemaSource.get_default().lookup('org.gnome.shell',True) is None
before="['first.desktop', 'second.desktop']"
subprocess.run(['dconf','write','/org/gnome/shell/favorite-apps',before],check=True)
s=pinned_settings(native=True);assert s.get_strv('favorite-apps')==['first.desktop','second.desktop']
assert subprocess.check_output(['dconf','read','/org/gnome/shell/favorite-apps'],text=True).strip()==before
s.set_strv('favorite-apps',['second.desktop','first.desktop']);Gio.Settings.sync()
assert pinned_settings(native=True).get_strv('favorite-apps')==['second.desktop','first.desktop']
assert subprocess.check_output(['dconf','read','/org/gnome/shell/favorite-apps'],text=True).strip()==before
print('PASS: actual legacy dconf pins migrate without the removed schema; native edits preserve legacy data')
"""],env=env,check=True)
