#!/usr/bin/python3
"""Real installed native session checks; invoke as the graphical QA user."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
sys.path.insert(0, '/usr/share/saffroncore/native')
from ipc import request

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--native-only',action='store_true',help='Also verify GNOME desktop packages are uninstalled')
args=parser.parse_args()

assert os.environ['XDG_CURRENT_DESKTOP'] == 'SaffronCore'
assert subprocess.run(['pgrep','-u',str(os.getuid()),'-x','gnome-shell'],capture_output=True).returncode == 1
started=time.monotonic()
while True:
    try:
        views=request('window-rules/list-views')
    except OSError:
        views=[]
    if any(v.get('app-id')=='saffroncore-shelf' for v in views):
        break
    assert time.monotonic()-started<30, 'Native Shelf was not ready within 30 seconds'
    time.sleep(.25)
assert any(v['app-id'] == 'saffroncore-shelf' for v in views), views
assert any(v['app-id'] == 'saffroncore-background' for v in views), views
for process in ('wayfire','mako','swayidle'):
    subprocess.run(['pgrep','-u',str(os.getuid()),'-x',process],check=True,stdout=subprocess.DEVNULL)
protocols = subprocess.check_output(['wayland-info'],text=True)
for protocol in ('zwlr_layer_shell_v1','ext_session_lock_manager_v1','zwlr_screencopy_manager_v1','wp_viewporter','zwp_pointer_gestures_v1'):
    assert protocol in protocols, protocol
if args.native_only:
    for package in ('gnome-shell','gnome-session','gnome-control-center','gdm3','gnome-software','saffroncore-gnome-session'):
        state=subprocess.run(['dpkg-query','-W','-f=${db:Status-Status}',package],capture_output=True,text=True)
        assert state.stdout.strip()!='installed',package
    assert not Path('/usr/share/wayland-sessions/gnome.desktop').exists()
assert Path('/etc/pam.d/swaylock').exists()
plugins=request('wayfire/get-config-option',{'option':'core/plugins'})['value'].split()
assert 'saffroncore-session-lock' in plugins and 'session-lock' not in plugins
assert (Path(os.environ['XDG_RUNTIME_DIR'])/'saffroncore-native').stat().st_mode & 0o077 == 0
print(json.dumps({'views':views,'configuration':request('wayfire/configuration'),
    'native_only_packages_checked':args.native_only,
    'status':'PASS: native compositor/surfaces, patched lock module, essential protocols, agents and private IPC'},indent=2))
