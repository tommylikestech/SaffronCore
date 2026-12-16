#!/usr/bin/env python3
"""Run in the installed native session. Never install an app in this unit check."""
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, '/usr/share/saffroncore')
sys.path.insert(0, '/usr/share/saffroncore/native')
import android_apps as android
from shelf_pins import place

pins = ['one', 'missing', 'two', 'three']
assert place(pins, 'one', 'three', True) == ['missing', 'two', 'three', 'one']
assert place(pins, 'three', 'one', False) == ['three', 'one', 'missing', 'two']
assert place(pins, 'two', 'two', False) == pins
assert place(pins, 'one', 'removed', True) == pins
assert place(pins, 'new', 'two', False) == ['one','missing','new','two','three']

pkg = 'org.fdroid.fdroid'
stamp = (1, 1)
with patch.object(android, 'launcher_stamp', side_effect=[None, stamp]+[(2, 2)]*5), \
        patch.object(android, 'installer_busy', side_effect=[True, True, True, False, False]), \
        patch.object(android.time, 'monotonic', side_effect=range(50)), \
        patch.object(android, 'command', return_value='packageName: '+pkg) as command, \
        patch.object(android.time, 'sleep') as sleep:
    android.wait_for_launcher(pkg, stamp, android.time.monotonic()+40)
    assert sleep.call_count == 5 and command.call_count == 1
    assert command.call_args.args[1:] == ('app','list')
    try:
        android.wait_for_launcher(pkg, stamp, 0)
    except RuntimeError:
        pass
    else:
        raise AssertionError('Timed out launch should be rejected')

with tempfile.TemporaryDirectory() as root, patch.object(android.GLib, 'get_user_data_dir', return_value=root):
    sessions = Path(root)/'waydroid/data/system/install_sessions.xml'
    assert android.installer_busy() is None
    sessions.parent.mkdir(parents=True)
    sessions.write_bytes(b'ABX\0sessions\0installerPackageName\x00\x07android')
    assert android.installer_busy()
    sessions.write_bytes(b'<sessions/>')
    assert android.installer_busy() is False
    apk = Path(root)/'waydroid/data/app/~~test'/(pkg+'-token')/'base.apk'
    apk.parent.mkdir(parents=True)
    apk.write_bytes(b'present')
    digest = android.apk_digest(apk)
    assert android.installed_copy(pkg, digest, 7)
    apk.write_bytes(b'changed')
    assert not android.installed_copy(pkg, digest, 7)
    assert not android.installed_copy('org.other.app', digest, 7)

with patch.object(android, 'session', return_value=[]), patch.object(android, 'command') as command:
    assert not android.launch(pkg, lambda _: None)
    command.assert_not_called()
with patch.object(android, 'command', return_value='false') as command:
    assert android.launch(pkg, lambda _: None, ready=True)
    assert [call.args[1:] for call in command.call_args_list] == [
        ('app', 'launch', pkg), ('prop', 'get', 'persist.waydroid.multi_windows'), ('show-full-ui',)]
with patch.object(android, 'command', return_value='true') as command:
    assert android.launch(pkg, lambda _: None, ready=True)
    assert command.call_count == 2

print('PASS: pin ordering, stale entries, launcher readiness, timeout, APK equality, missing apps and Android display modes')
