#!/usr/bin/python3
"""Installed Beta 2 checks. Run unprivileged in a disposable QEMU session."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import zipfile

assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
assert os.geteuid() != 0 and os.environ['XDG_SESSION_DESKTOP'] == 'saffroncore-native'
sys.path[:0] = ['/usr/share/saffroncore', '/usr/share/saffroncore/native']
import android_apps as android
from gi.repository import GLib, Gio, Gtk
from brightness import panel, level, set_level, Brightness
from device_settings import best_match
from preferences import matches

assert best_match('brightness') == ('power',)
assert best_match('apk') == ('android',)
assert best_match('night light') is None
assert 'devices' in matches('Android')
assert 'updates' in matches('beta')
assert not android.enabled()
assert os.access(android.SETUP, os.X_OK)
assert subprocess.run(['pkaction', '--action-id', 'org.saffroncore.android.setup'],
                      capture_output=True, text=True).stdout.strip() == 'org.saffroncore.android.setup'
assert not Path('/usr/bin/waydroid').exists()
handler = Gio.AppInfo.get_default_for_type(android.MIME, False)
assert handler and handler.get_id() == 'org.saffroncore.Android.desktop', handler
print('Default APK handler', handler.get_id())
for kind in ('application/vnd.debian.binary-package', 'application/x-deb'):
    installer = Gio.AppInfo.get_default_for_type(kind, False)
    assert installer and installer.get_id() == 'org.saffroncore.PackageInstaller.desktop', (kind, installer)
    print('Default Debian installer', kind, installer.get_id())


def finish_check(app):
    deadline = time.monotonic() + 8
    context = GLib.MainContext.default()
    while app.busy and time.monotonic() < deadline:
        if not context.iteration(False):
            time.sleep(.001)
    assert not app.busy

with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    assert panel(root) is None
    for name, kind, maximum, current in [('acpi_video0', 'firmware', 15, 3),
            ('intel_backlight','raw',1200,600), ('broken','raw',0,500)]:
        directory = root/name
        directory.mkdir()
        for key, value in [('max_brightness',maximum),('brightness',current),('type',kind)]:
            (directory/key).write_text(str(value))
    assert panel(root) == ('intel_backlight', 1200, 600)
    assert level(1200, 55) == 660 and level(15, 0) == 1 and level(15, 150) == 15
    apk = root/'no action.apk'
    apk.write_bytes(b'not an apk')
    try:
        android.install(apk, 'org.saffroncore.test')
    except RuntimeError as error:
        assert 'Enable Android' in str(error)
    else:
        raise AssertionError('APK accepted without explicit opt-in')
    app = android.Android(apk)
    app.register(None)
    app.activate()
    finish_check(app)
    assert not app.staged and 'not an Android package' in app.status.get_text()
    assert [child.get_label() for child in app.actions] == ['Choose APK…', 'Cancel']
    with zipfile.ZipFile(apk, 'w') as archive:
        archive.writestr('AndroidManifest.xml', 'test fixture')
    contents = apk.read_bytes()
    app.begin()
    finish_check(app)
    staged = app.staged
    apk.write_bytes(b'replaced')
    assert staged.read_bytes() == contents
    assert app.actions.get_first_child().get_label() == 'Enable Android'
    assert not android.enabled()
    app.window.close()
    app.quit()
    app.cleanup()
    assert not staged.exists()

control = Brightness()
assert control.get_visible() == bool(panel())
control.close()
# Go through the real logind API, with an intentionally absent device. Never
# change the brightness of the machine hosting the tests.
try:
    set_level('saffroncore-test-not-a-device', 1)
except GLib.Error as error:
    print('logind rejected nonexistent device:', error)
    assert 'UnknownObject' not in str(error) and 'UnknownMethod' not in str(error)
else:
    raise AssertionError('Unexpected success on nonexistent hardware')
for direction in ('Up', 'Down'):
    subprocess.run(['gdbus','call','--session','--dest','org.saffroncore.Shell',
                    '--object-path','/org/saffroncore/Shell','--method',
                    'org.saffroncore.Shell.Brightness'+direction], check=True)
print('PASS: native search, opt-in APK routing, backlight selection, logind path and Shell actions')
