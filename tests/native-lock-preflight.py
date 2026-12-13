#!/usr/bin/python3
"""Exercise installed startup against a real compositor without lock support.

Disposable QEMU only. No credentials, installed-file changes or desktop agents.
The nested headless compositor owns a private runtime directory and is cleaned up.
"""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
assert os.getuid() != 0, 'Run as the graphical QA account'
with tempfile.TemporaryDirectory(prefix='saffroncore-lock-preflight-') as folder:
    root = Path(folder)
    root.chmod(0o700)
    config = root/'wayfire.ini'
    config.write_text('[core]\nplugins =\nxwayland = false\n'
                      '[autostart]\nautostart_wf_shell = false\n')
    env = os.environ.copy()
    for key in ('WAYLAND_DISPLAY', 'DISPLAY', 'WAYFIRE_SOCKET', '_WAYFIRE_SOCKET',
                'SAFFRONCORE_SESSION_PID'):
        env.pop(key, None)
    env.update(XDG_RUNTIME_DIR=str(root), WLR_BACKENDS='headless',
               WLR_HEADLESS_OUTPUTS='1',
               WLR_RENDER_DRM_DEVICE='/dev/dri/renderD128')
    with (root/'compositor.log').open('w+') as log:
        compositor = subprocess.Popen(['wayfire', '-c', str(config)], env=env,
                                      stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic()+10
            sockets = []
            while time.monotonic() < deadline and compositor.poll() is None:
                sockets = [p for p in root.glob('wayland-*') if p.is_socket()]
                if sockets:
                    break
                time.sleep(.1)
            if not sockets:
                log.seek(0)
                raise AssertionError('QA compositor did not start: '+log.read())
            env['WAYLAND_DISPLAY'] = sockets[0].name
            protocols = subprocess.run(['wayland-info'], env=env, check=True,
                                       capture_output=True, text=True, timeout=5)
            assert 'ext_session_lock_manager_v1' not in protocols.stdout
            env['SAFFRONCORE_SESSION_PID'] = str(compositor.pid)
            result = subprocess.run(
                ['python3', '/usr/share/saffroncore/native/startup.py'],
                env=env, capture_output=True, text=True, timeout=10)
            assert result.returncode != 0
            assert 'compositor lock protocol unavailable' in result.stderr, result.stderr
            compositor.wait(timeout=5)
            print(json.dumps({
                'result': 'PASS',
                'real_compositor_has_lock_protocol': False,
                'startup_refused': True,
                'owned_compositor_stopped': True,
                'startup_exit_code': result.returncode,
                'scope': 'Missing protocol preflight only; not lock privacy certification'
            }, indent=2))
        finally:
            if compositor.poll() is None:
                compositor.terminate()
                try:
                    compositor.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    compositor.kill()
                    compositor.wait()
