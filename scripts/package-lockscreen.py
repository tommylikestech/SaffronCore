#!/usr/bin/python3
"""Build the branded locker from pinned source; never install or publish it."""
import argparse,difflib,hashlib,json,os,shutil,subprocess,tarfile,tempfile
from pathlib import Path
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('output',type=Path)
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
package=root/'packages/saffroncore-lockscreen'
vendor=root/'vendor/swaylock'
metadata=json.loads((vendor/'upstream.json').read_text())
archive=vendor/'swaylock-1.8.2.tar.xz'
assert hashlib.sha256(archive.read_bytes()).hexdigest()==metadata['archive_sha256']
version=(root/'VERSION').read_text().strip()
control=(package/'debian/control').read_text()
assert f'Version: {version}\n' in control
assert subprocess.check_output(['dpkg','--print-architecture'],text=True).strip()=='amd64'
args.output.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(prefix='saffroncore-lock-') as temporary:
 temp=Path(temporary)
 with tarfile.open(archive) as source:
  for member in source:
   assert not member.name.startswith('/') and '..' not in Path(member.name).parts
   assert not member.issym() and not member.islnk()
  source.extractall(temp,filter='data')
 work=temp/'swaylock-1.8.2';original={name:(work/name).read_text() for name in ('main.c','render.c','password.c','include/swaylock.h','meson.build')}
 def replace(name,old,new):
  path=work/name;value=path.read_text();assert value.count(old)==1,(name,old)
  path.write_text(value.replace(old,new))
 replace('main.c','#include "swaylock.h"','#include "swaylock.h"\n#include "saffron-ui.h"\n#include <systemd/sd-daemon.h>')
 replace('main.c','\tif (state.args.daemonize) {','\tsd_notify(0, "READY=1");\n\tif (state.args.daemonize) {')
 replace('main.c','\tstate.test_surface = cairo_image_surface_create',
         '\tsaffron_ui_init(&state);\n\tstate.test_surface = cairo_image_surface_create')
 replace('main.c','\tstate.run_display = true;','\tsaffron_ui_start(&state);\n\tstate.run_display = true;')
 replace('main.c','\t\t\t// Authentication succeeded\n\t\t\tstate.run_display = false;',
         '\t\t\t// Authentication succeeded\n\t\t\tstate.authenticated = true;\n\t\t\tstate.run_display = false;')
 replace('main.c','\text_session_lock_v1_unlock_and_destroy(state.ext_session_lock_v1);',
         '\t// Only successful PAM authentication may explicitly unlock.\n'
         '\t// Signals or a failing event loop leave the compositor locked.\n'
         '\tif (!state.authenticated) return EXIT_FAILURE;\n'
         '\text_session_lock_v1_unlock_and_destroy(state.ext_session_lock_v1);')
 replace('include/swaylock.h','bool run_display, locked;','bool run_display, locked, authenticated;')
 # Display metadata only. Byte lengths, buffer operations, transport and PAM
 # remain authoritative; presentation never reads the password buffer.
 replace('include/swaylock.h','struct swaylock_password {\n\tsize_t len;',
         'struct swaylock_password {\n\tsize_t len;\n\tsize_t display_length;')
 replace('main.c','\tstate.password.len = 0;',
         '\tstate.password.len = 0;\n\tstate.password.display_length = 0;')
 replace('password.c','\tpw->len = 0;',
         '\tpw->len = 0;\n\tpw->display_length = 0;')
 replace('password.c','\t\tpw->buffer[pw->len] = 0;',
         '\t\tpw->buffer[pw->len] = 0;\n\t\tif (pw->display_length) --pw->display_length;')
 replace('password.c','\tpw->len += utf8_size;',
         '\tpw->len += utf8_size;\n\t++pw->display_length;')
 # Retain the upstream renderer as a recovery path; normal presentation uses ours.
 render=original['render.c']
 assert render.count('\trender_frame(surface);')==1
 render=render.replace('\trender_frame(surface);','\tif (!saffron_ui_render(surface)) render_frame(surface);')
 anchor='\t// Compute the size of the buffer needed'
 assert render.count(anchor)==1
 render=render.replace(anchor,'\tif (!text) text = "Password";\n'
  '\tlayout_text = "SaffronCore recovery - press Enter";\n\n'+anchor)
 render=render.replace('#include "swaylock.h"','#include "swaylock.h"\n#include "saffron-ui.h"')
 anchor='\t\tcairo_restore(cairo);\n\t\tcairo_identity_matrix(cairo);'
 assert render.count(anchor)==1
 render=render.replace(anchor,'\t\tcairo_set_operator(cairo, CAIRO_OPERATOR_OVER);\n'
  '\t\tcairo_set_source_rgba(cairo, 0.02, 0.03, 0.07, 0.56);\n\t\tcairo_paint(cairo);\n'+anchor)
 (work/'render.c').write_text(render)
 replace('meson.build',"\tcairo,","\tcairo,\n\tdependency('pangocairo'),\n\tdependency('libsystemd'),")
 replace('meson.build',"\t'render.c',","\t'render.c',\n\t'saffron-ui.c',")
 shutil.copy2(package/'src/saffron-ui.c',work/'saffron-ui.c')
 shutil.copy2(package/'src/saffron-ui.h',work/'include/saffron-ui.h')
 patch=''.join(''.join(difflib.unified_diff(original[name].splitlines(True),(work/name).read_text().splitlines(True),
                fromfile='a/'+name,tofile='b/'+name)) for name in original)
 build=temp/'build'
 environment=os.environ.copy();environment['SOURCE_DATE_EPOCH']='1796812800'
 environment['CFLAGS']='-O2 -fstack-protector-strong -Wformat -Werror=format-security -D_FORTIFY_SOURCE=3 -fPIE -fstack-clash-protection -fcf-protection'
 environment['LDFLAGS']='-Wl,-z,relro,-z,now,-z,noexecstack -pie'
 subprocess.run(['meson','setup',str(build),str(work),'--buildtype=release','--wrap-mode=nodownload',
  '-Dpam=enabled','-Dgdk-pixbuf=enabled','-Dman-pages=disabled','-Db_lto=true'],check=True,env=environment)
 subprocess.run(['meson','compile','-C',str(build),'-j','2'],check=True,env=environment)
 # Exercise actual patched input, rejected full-buffer input and clearing.
 # The test binary is never included in the installed package.
 test=package/'tests/password-display.c'
 generated_configs=list(build.rglob('config.h'));assert len(generated_configs)==1
 dependencies=subprocess.check_output(['pkg-config','--cflags','--libs','cairo','wayland-client','xkbcommon','gdk-pixbuf-2.0'],text=True).split()
 subprocess.run(['cc','-O1','-g','-ffunction-sections','-fdata-sections',
  '-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(work),'-I'+str(work/'include'),'-I'+str(generated_configs[0].parent),
  str(test),str(work/'unicode.c'),'-Wl,--gc-sections','-o',str(temp/'password-display-test'),*dependencies],check=True)
 subprocess.run([str(temp/'password-display-test')],check=True)
 staged=temp/'package';binary=staged/'usr/libexec/saffroncore-lockscreen'
 binary.parent.mkdir(parents=True);shutil.copy2(build/'swaylock',binary);binary.chmod(0o755)
 subprocess.run(['strip','--strip-unneeded',str(binary)],check=True)
 docs=staged/'usr/share/doc/saffroncore-lockscreen';docs.mkdir(parents=True)
 for name in ('LICENSE','upstream.json','swaylock-1.8.2.tar.xz'):shutil.copy2(vendor/name,docs/name)
 shutil.copy2(root/'LICENSE',docs/'LICENSE-SaffronCore')
 shutil.copy2(root/'docs/NATIVE-AUTHENTICATION.md',docs/'architecture.md')
 shutil.copy2(Path(__file__),docs/'package-lockscreen.py')
 for name in ('saffron-ui.c','saffron-ui.h'):shutil.copy2(package/'src'/name,docs/name)
 shutil.copy2(test,docs/'password-display.c')
 (docs/'saffroncore.patch').write_text(patch)
 (docs/'copyright').write_text('Swaylock 1.8.2: MIT; see LICENSE and upstream.json.\n'
  'SaffronCore presentation and integration: GPL-3.0-or-later; see LICENSE-SaffronCore.\n'
  'Complete pinned upstream archive, applied patch and SaffronCore source are included.\n')
 debian=staged/'DEBIAN';debian.mkdir()
 installed=sum((p.stat().st_size+1023)//1024 for p in staged.rglob('*') if p.is_file())
 (debian/'control').write_text(control+f'Installed-Size: {installed}\n')
 for path in staged.rglob('*'):
  path.chmod(0o755 if path.is_dir() or path==binary else 0o644)
 subprocess.run(['dpkg-deb','--root-owner-group','--build',str(staged),
  str(args.output/f'saffroncore-lockscreen_{version}_amd64.deb')],check=True,env=environment)
