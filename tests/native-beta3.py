#!/usr/bin/python3
"""Run as the signed-in test account in the native Debian 13 QEMU guest."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

assert os.geteuid() and Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
sys.path.insert(0, '/usr/share/saffroncore')
import file_protection as files
import android_apps as android


with tempfile.TemporaryDirectory() as root:
    target = Path(root)
    files.HOLD = target/'held'
    files.private(files.HOLD)
    sample = target/'download.txt'
    sample.write_text('first')
    sample.chmod(0o755)
    key = files.hold(sample, sample.lstat())
    assert not sample.exists()
    stored = files.item_path(key)/'payload'
    assert (stored.stat().st_mode & 0o777) == 0o600
    token = files.read(key)['token']
    sample.write_text('other')
    restored = files.decision(key, token, 'keep', target)
    assert restored.read_text() == 'first' and sample.read_text() == 'other'

    key = files.hold(restored, restored.lstat())
    with patch.object(files, 'definitions_ready', return_value=False):
        assert files.check_batch([key], target) == ['database']
    assert not restored.exists()
    try:
        files.decision(key, token, 'delete')
    except ValueError:
        pass
    else:
        raise AssertionError('stale decision accepted')
    files.decision(key, files.read(key)['token'], 'delete')
    assert not files.item_path(key).exists() and sample.read_text() == 'other'

    def change_during_scan(paths):
        paths[0].write_text('different')
        return ['clear']

    key = files.hold(sample, sample.lstat())
    with patch.object(files, 'scan', change_during_scan):
        assert files.check_batch([key], target) == ['changed']
    assert not sample.exists()
    sample.symlink_to(restored)
    assert not files.regular(sample.lstat())
    assert not list(target.glob('1-*'))

    app = 'packageName: com.android.settings'
    with patch.object(android.time, 'sleep'), patch.object(android, 'command', side_effect=[
            subprocess.TimeoutExpired('test probe', 15), RuntimeError('not ready'), app, '', app, '1']) as probe:
        assert android.wait_for_apps(android.time.monotonic()+90, lambda _: None) == [app]
        assert probe.call_count == 6
    with patch.object(android, 'command') as probe:
        try:
            android.wait_for_apps(android.time.monotonic()-1, lambda _: None)
        except RuntimeError:
            pass
        else:
            raise AssertionError('readiness deadline ignored')
        probe.assert_not_called()
    if len(sys.argv) == 2:
        fixture = Path(sys.argv[1])
        name, signer, sdk = android.inspect_apk(fixture)
        assert name == 'org.saffroncore.betatest' and len(signer) == 64 and sdk == 26
        corrupt = target/'damaged.apk'
        data = bytearray(fixture.read_bytes())
        data[80] ^= 1
        corrupt.write_bytes(data)
        try:
            android.inspect_apk(corrupt)
        except RuntimeError:
            pass
        else:
            raise AssertionError('damaged APK was accepted')

print('PASS private capture, collisions, missing definitions, stale choices, changed bytes, Android readiness')
