#!/usr/bin/env python3
"""Build isolated native-session compositor fixes on Debian 13, without publishing."""
import argparse
import hashlib
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('output',type=Path)
args=parser.parse_args()
source=Path(__file__).resolve().parents[1]
version=(source/'VERSION').read_text().strip()
assert subprocess.check_output(['dpkg-query','-W','-f=${Version}','wayfire-dev'],text=True)=='0.9.0-5'
assert subprocess.check_output(['dpkg','--print-architecture'],text=True).strip()=='amd64'
vendor=source/'vendor/wayfire-session-lock'
control=(source/'packages/saffroncore-wayfire-security/debian/control').read_text()
assert f'Version: {version}\n' in control
args.output.mkdir(parents=True,exist_ok=True)
flags=shlex.split(subprocess.check_output(['pkg-config','--cflags','--libs','wayfire'],text=True))
with tempfile.TemporaryDirectory(prefix='saffroncore-security-') as temporary, tempfile.TemporaryDirectory(prefix='saffroncore-security-compile-') as compile_temporary:
    root=Path(temporary)
    compile_dir=Path(compile_temporary)
    shutil.copyfile(vendor/'session-lock.cpp',compile_dir/'session-lock.cpp')
    subprocess.run(['patch','--batch','-p1','-i',str((vendor/'debian-0.9-compat.patch').resolve())],cwd=compile_dir,check=True)
    library=root/'usr/lib/x86_64-linux-gnu/wayfire/libsaffroncore-session-lock.so'
    library.parent.mkdir(parents=True)
    subprocess.run(['g++','-std=c++17','-O2','-fPIC','-shared','-DWAYFIRE_PLUGIN',
        '-DWLR_USE_UNSTABLE',str(compile_dir/'session-lock.cpp'),'-o',str(library),*flags],check=True)
    software_source=source/'packages/saffroncore-wayfire-security/src/software-sync.cpp'
    software_library=library.with_name('libsaffroncore-software-sync.so')
    subprocess.run(['g++','-std=c++17','-O2','-fPIC','-shared','-DWAYFIRE_PLUGIN',
        '-DWLR_USE_UNSTABLE',str(software_source),'-o',str(software_library),*flags],check=True)
    bridge_source=software_source.with_name('desktop-bridge.cpp')
    subprocess.run(['g++','-std=c++17','-O2','-fPIC','-shared','-DWAYFIRE_PLUGIN',
        '-DWLR_USE_UNSTABLE',str(bridge_source),'-o',str(library.with_name('libsaffroncore-desktop-bridge.so')),*flags],check=True)
    input_source=software_source.with_name('input-policy.cpp')
    subprocess.run(['g++','-std=c++17','-O2','-fPIC','-shared','-DWAYFIRE_PLUGIN',
        '-DWLR_USE_UNSTABLE','-fstack-protector-strong','-D_FORTIFY_SOURCE=3','-Wl,-z,relro,-z,now',
        '-ffile-prefix-map='+str(source)+'=.',str(input_source),'-o',
        str(library.with_name('libsaffroncore-input.so')),*flags,'-linput'],check=True)
    metadata=root/'usr/share/wayfire/metadata/saffroncore-session-lock.xml'
    metadata.parent.mkdir(parents=True)
    metadata.write_text('<wayfire><plugin name="saffroncore-session-lock"><_short>SaffronCore session lock</_short><_long>Upstream failure protection backport.</_long><category>Utility</category></plugin></wayfire>\n')
    metadata.with_name('saffroncore-software-sync.xml').write_text('<wayfire><plugin name="saffroncore-software-sync"><_short>SaffronCore software rendering</_short><category>Utility</category><option name="enabled" type="bool"><_short>Synchronize software frames</_short><default>true</default></option></plugin></wayfire>\n')
    metadata.with_name('saffroncore-desktop-bridge.xml').write_text('<wayfire><plugin name="saffroncore-desktop-bridge"><_short>SaffronCore desktop state</_short><category>Utility</category></plugin></wayfire>\n')
    shutil.copyfile(input_source.with_name('saffroncore-input.xml'),metadata.with_name('saffroncore-input.xml'))
    docs=root/'usr/share/doc/saffroncore-wayfire-security'
    shutil.copytree(vendor,docs)
    (docs/'copyright').write_text('Files: session-lock.cpp compiled-session-lock.cpp debian-0.9-compat.patch\n'
        'License: MIT\n\n'+(vendor/'LICENSE').read_text()+
        '\nFiles: software-sync.cpp desktop-bridge.cpp input-policy.cpp saffroncore-input.xml package-native-security.py\nCopyright: 2026 SaffronCore Project\n'
        'License: GPL-3.0-or-later\nSee software-sync-COPYING for the complete license.\n')
    shutil.copyfile(software_source,docs/'software-sync.cpp')
    shutil.copyfile(bridge_source,docs/'desktop-bridge.cpp')
    shutil.copyfile(input_source,docs/'input-policy.cpp')
    shutil.copyfile(input_source.with_name('saffroncore-input.xml'),docs/'saffroncore-input.xml')
    shutil.copyfile(source/'scripts/package-native-security.py',docs/'package-native-security.py')
    shutil.copyfile('/usr/share/doc/nlohmann-json3-dev/copyright',docs/'nlohmann-json-copyright')
    shutil.copyfile(source/'LICENSE',docs/'software-sync-COPYING')
    shutil.copyfile(compile_dir/'session-lock.cpp',docs/'compiled-session-lock.cpp')
    (docs/'SOURCE-SHA256').write_text(''.join(hashlib.sha256((docs/name).read_bytes()).hexdigest()+'  '+name+'\n'
        for name in ('compiled-session-lock.cpp','software-sync.cpp','desktop-bridge.cpp','input-policy.cpp')))
    (root/'DEBIAN').mkdir()
    size=sum((p.stat().st_size+1023)//1024 for p in root.rglob('*') if p.is_file())
    (root/'DEBIAN/control').write_text(control+f'Installed-Size: {size}\n')
    for path in root.rglob('*'):
        path.chmod(0o755 if path.is_dir() else 0o644)
    subprocess.run(['dpkg-deb','--root-owner-group','--build',str(root),
        str(args.output/f'saffroncore-wayfire-security_{version}_amd64.deb')],check=True)
