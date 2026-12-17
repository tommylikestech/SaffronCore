"""Disposable QEMU VM only: compare real user data across the OTA reboot."""
import hashlib,json,os,pwd,subprocess,sys,ast
from pathlib import Path
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
account=pwd.getpwnam('pilot'); home=Path(account.pw_dir)
version=sys.argv[2] if len(sys.argv)>2 else '1.2.12'
record=Path('/var/tmp/saffroncore-data-baseline-'+version+'.json')
paths=['Documents/keep-this.txt','Pictures/keep-this.bin','.config/qa-editor/settings.json','.local/share/saffroncore/notes.json','.local/share/backgrounds/keep-this.svg']
user=['runuser','-u','pilot','--','env',f'DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/{account.pw_uid}/bus']
preferences=[('org.gnome.shell','favorite-apps'),('org.gnome.desktop.background','picture-uri'),('org.gnome.desktop.interface','clock-format'),('org.gnome.desktop.interface','font-name'),('org.gnome.shell.extensions.saffroncore','show-desktop-cards')]
def digest(data):return hashlib.sha256(data).hexdigest()
def preference(schema,key):
 if schema=='org.gnome.shell' and Path('/usr/share/wayland-sessions/saffroncore-native.desktop').exists():
  legacy=subprocess.check_output(user+['dconf','read','/org/gnome/shell/favorite-apps'],text=True).strip()
  pins=subprocess.check_output(user+['gsettings','get','org.saffroncore.desktop',key],text=True).strip()
  expected=ast.literal_eval(legacy)
  if '--native-apps' in sys.argv and sys.argv[1]=='verify':
   assert not Path('/usr/share/applications/org.gnome.Nautilus.desktop').exists()
   assert Path('/usr/share/applications/thunar.desktop').exists()
   expected=['thunar.desktop' if p=='org.gnome.Nautilus.desktop' else p for p in expected]
  assert expected==ast.literal_eval(pins),(expected,pins)
  return legacy
 return subprocess.check_output(user+['gsettings','get',schema,key],text=True).strip()
def snapshot():
 shadow=next(line for line in Path('/etc/shadow').read_text().splitlines() if line.startswith('pilot:'))
 return {'files':{name:{'sha256':digest((home/name).read_bytes()),'mode':(home/name).stat().st_mode&0o777,'uid':(home/name).stat().st_uid} for name in paths},
         'preferences':{schema+'/'+key:preference(schema,key) for schema,key in preferences},
         'account':{'uid':account.pw_uid,'gid':account.pw_gid,'home':account.pw_dir,'password_record_hash':digest(shadow.encode())},
         'edited_config_hash':digest(Path('/etc/xdg/autostart/org.saffroncore.Welcome.desktop').read_bytes())}
if sys.argv[1]=='setup':
 assert not record.exists()
 contents=[b'Keep my documents.\n\xe4\xbd\xa0\xe5\xa5\xbd\n',os.urandom(256*1024),b'{"font_size":15,"theme":"custom"}\n',
  json.dumps({'notes':[{'id':'preserve-this-note','text':'Keep my notes\nSecond line, with caf\u00e9.'}],'tasks':[{'text':'Keep my unfinished task','done':False}]}).encode(),
  Path('/usr/share/backgrounds/saffroncore/paper.svg').read_bytes()]
 for name,data in zip(paths,contents):
  dest=home/name
  dest.parent.mkdir(parents=True,exist_ok=True); dest.write_bytes(data);dest.chmod(0o600);os.chown(dest,account.pw_uid,account.pw_gid)
  parent=dest.parent
  while parent!=home:
   os.chown(parent,account.pw_uid,account.pw_gid);parent=parent.parent
 for schema,key,value in [
  ('org.gnome.shell','favorite-apps',"['org.saffroncore.Notes.desktop', 'firefox-esr.desktop', 'org.gnome.Nautilus.desktop']"),
  ('org.gnome.desktop.background','picture-uri',(home/'.local/share/backgrounds/keep-this.svg').as_uri()),
  ('org.gnome.desktop.interface','clock-format','24h'),
  ('org.gnome.desktop.interface','font-name','Inter 12'),
  ('org.gnome.shell.extensions.saffroncore','show-desktop-cards','false')]:
  if schema=='org.gnome.shell' and Path('/usr/share/wayland-sessions/saffroncore-native.desktop').exists():
   subprocess.run(user+['dconf','write','/org/gnome/shell/favorite-apps',value],check=True)
   schema='org.saffroncore.desktop'
  subprocess.run(user+['gsettings','set',schema,key,value],check=True)
 with Path('/etc/xdg/autostart/org.saffroncore.Welcome.desktop').open('a') as f:f.write('\n# Preserve my local configuration\n')
 record.write_text(json.dumps(snapshot(),indent=2));record.chmod(0o600)
 print('Saved document, picture, editor settings, Notes/tasks, wallpaper, preferences, account and modified configuration baselines')
else:
 expected=json.loads(record.read_text());actual=snapshot()
 if version=='1.3.0':
  key='org.gnome.shell/favorite-apps'
  previous=ast.literal_eval(expected['preferences'][key])
  assert ast.literal_eval(actual['preferences'][key])==previous+['org.saffroncore.Welcome.desktop']
  expected['preferences'][key]=actual['preferences'][key]
 assert actual==expected, [key for key in expected if expected[key]!=actual[key]]
 assert subprocess.check_output(['dpkg-query','-W','-f=${Version}','saffroncore-desktop'],text=True)==version
 assert 'VERSION_ID="'+('1.1' if version=='1.2.12' else version)+'"' in Path('/etc/os-release').read_text()
 assert not subprocess.check_output(['dpkg','--audit'],text=True)
 print('PASS: OTA retained all five personal files byte-for-byte, Notes/tasks, file ownership/modes, favorites, wallpaper, widget preference, account/password and modified config')
