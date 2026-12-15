#!/usr/bin/python3
"""Check power confirmations in a disposable, signed-in QEMU desktop.

No real power requests should be made in this regression test. Separately
exercise inhibition, reboot and shutdown using the real Shelf in QEMU.
"""
from pathlib import Path
import os
import sys
from unittest.mock import patch

assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
assert os.getuid() != 0
sys.path.insert(0, '/usr/share/saffroncore/native')
from shell import Adw, Desktop, Gio, GLib


class Session:
    power_dialog = None
    power_request = None
    confirm_power = Desktop.confirm_power


Adw.init()
with patch.object(Gio.Subprocess, 'new') as spawn:
    for action in ('reboot', 'poweroff'):
        desktop = Session()
        desktop.confirm_power('invalid')
        assert desktop.power_dialog is None
        with patch('os.path.lexists', return_value=True):
            desktop.confirm_power(action)
        prompt = desktop.power_dialog
        assert prompt.get_default_response() == prompt.get_close_response() == 'cancel'
        assert 'update' in prompt.get_body()
        assert prompt.has_response(action)
        desktop.confirm_power(action)
        assert prompt is desktop.power_dialog
        prompt.emit('response', 'cancel')
        prompt.force_close()
        spawn.assert_not_called()
        desktop.confirm_power(action)
        prompt = desktop.power_dialog
        prompt.emit('response', action)
        prompt.force_close()
        desktop.confirm_power(action)
        assert desktop.power_dialog is None
        spawn.assert_called_once_with(
            ['/usr/bin/systemctl', '--check-inhibitors=yes', action],
            Gio.SubprocessFlags.STDERR_PIPE)
        spawn.return_value.communicate_utf8_async.assert_called_once()
        spawn.reset_mock()
        while GLib.MainContext.default().pending():
            GLib.MainContext.default().iteration(False)
print('PASS power actions require confirmation, respect blockers and ignore duplicates')
