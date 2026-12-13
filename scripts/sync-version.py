#!/usr/bin/env python3
"""One version for the product, desktop and updater; historical releases stay intact."""
from pathlib import Path
import re,sys
root=Path(__file__).resolve().parents[1]
version=(root/'VERSION').read_text(encoding='utf-8').strip()
assert re.fullmatch(r'[1-9][0-9]*\.[0-9]+\.[0-9]+(?:~(?:alpha|beta)[1-9][0-9]*)?',version)
channel=(root/'CHANNEL').read_text(encoding='utf-8').strip()
assert channel in ('stable', 'testing')
label='Internal Alpha '+version.split('~alpha',1)[1] if '~alpha' in version else ('Beta '+version.split('~beta',1)[1] if '~beta' in version else channel.title())
if '~' in version: assert channel=='testing', 'Prerelease builds require Testing'
desktop=root/'packages/saffroncore-desktop'
updates=root/'packages/saffroncore-recovery-update'
changes={
 root/'packages/saffroncore-native-desktop/debian/control':('^Version: .*$', 'Version: '+version),
 root/'packages/saffroncore-greeter-recovery/debian/control':('^Version: .*$', 'Version: '+version),
 root/'packages/saffroncore-greeter-theme/root/usr/share/sddm/themes/saffroncore/metadata.desktop':('^Version=.*$', 'Version='+version),
 root/'packages/saffroncore-greeter-theme/debian/control':('^Version: .*$', 'Version: '+version),
 root/'packages/saffroncore-lockscreen/debian/control':('^Version: .*$', 'Version: '+version),
 root/'packages/saffroncore-wayfire-security/debian/control':('^Version: .*$', 'Version: '+version),
 root/'packages/saffroncore-native-session/debian/control':('^Version: .*$', 'Version: '+version),
 desktop/'debian/control':('^Version: .*$', 'Version: '+version),
 updates/'debian/control':('^Version: .*$', 'Version: '+version),
 desktop/'root/etc/saffroncore-release':('^SAFFRONCORE_VERSION=.*$', 'SAFFRONCORE_VERSION='+version),
}
expected={}
readme=root/'README.md'
text=readme.read_text(encoding='utf-8')
expected[readme]=re.sub(r'(This checkout contains the optional native session\. This branch is \*\*local development\*\*, version\s*\n)`[^`]+`',
    lambda match: match[1]+'`'+version+'`',text)
for path,(pattern,value) in changes.items():expected[path]=re.sub(pattern,value,path.read_text(encoding='utf-8'),flags=re.M)
native=root/'packages/saffroncore-native-session/debian/control'
expected[native]=re.sub(r'saffroncore-wayfire-security \(= [^)]+\)',
    'saffroncore-wayfire-security (= '+version+')',expected[native])
expected[native]=re.sub(r'saffroncore-lockscreen \(= [^)]+\)',
    'saffroncore-lockscreen (= '+version+')',expected[native])
profile=root/'packages/saffroncore-native-desktop/debian/control'
expected[profile]=re.sub(r'(saffroncore-[a-z-]+) \(= [^)]+\)',
    lambda m:m[1]+' (= '+version+')',expected[profile])
expected[root/'config/includes.chroot/etc/saffroncore-release']=expected[desktop/'root/etc/saffroncore-release']
release=desktop/'root/usr/share/saffroncore/os-release'
text=release.read_text(encoding='utf-8')
for key,value in [('PRETTY_NAME',f'SaffronCore {version} ({label})'),('VERSION_ID',version),('VERSION',version+f' ({label})')]:
 text=re.sub('^'+key+'=.*$',key+'="'+value+'"',text,flags=re.M)
expected[release]=text
expected[desktop/'root/usr/share/saffroncore/version']=version+'\n'
expected[desktop/'root/usr/share/saffroncore/channel']=channel+'\n'
branding=desktop/'root/etc/calamares/branding/saffroncore/branding.desc'
text=branding.read_text(encoding='utf-8')
for key in ('version','shortVersion','versionedName','shortVersionedName'):
 value=version if key in ('version','shortVersion') else f'SaffronCore {version} ({label})'
 text=re.sub(r'(^\s*'+key+r':\s*).+$',lambda m:m[1]+'"'+value+'"',text,flags=re.M)
expected[branding]=text
slides=desktop/'root/etc/calamares/branding/saffroncore/show.qml'
expected[slides]=re.sub(r'Text \{ text: "SaffronCore[^"\n]*"',lambda _: f'Text {{ text: "SaffronCore {version}\\n{label}"',slides.read_text(encoding='utf-8'))
splash=root/'config/bootloaders/splash.svg'
expected[splash]=re.sub(r'>VERSION [^<]+ /  INTEL \+ AMD<','>VERSION '+version+'  /  INTEL + AMD<',splash.read_text(encoding='utf-8'))
guide=root/'docs/recovery/START-HERE.txt'
text=guide.read_text(encoding='utf-8')
text=re.sub(r'^SAFFRONCORE [0-9.a-z~]+ \([^)]*\)',f'SAFFRONCORE {version} ({label.upper()})',text)
text=re.sub(r'SaffronCore [0-9.a-z~]+ desktop integration',f'SaffronCore {version} desktop integration',text)
text=re.sub(r'saffroncore-recovery-update_[0-9.a-z~]+_all\.deb',f'saffroncore-recovery-update_{version}_all.deb',text)
text=re.sub(r'The product and (?:all six packages|all bundled SaffronCore packages) use [0-9.a-z~]+\.',f'The product and all bundled SaffronCore packages use {version}.',text)
expected[guide]=text
for path,text in expected.items():
 if '--check' in sys.argv:assert path.exists() and path.read_text(encoding='utf-8')==text,path
 else:path.write_text(text, encoding='utf-8', newline='\n')
print('SaffronCore product and package templates:',version)
