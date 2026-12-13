#!/usr/bin/python3
"""Real logind guard test; invoke from the active VM desktop terminal.

Run 'exclusive' normally, 'shared' with a second same-user graphical PAM
session, or 'outside' from a process outside any graphical login. This test
does not create the second PAM session or stop an exclusive desktop's target.
"""
import os
from pathlib import Path
import subprocess
import sys
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
sys.path.insert(0, '/usr/share/saffroncore/native')
from portal_session import PortalSession, exclusive_graphical_login

mode = sys.argv[1]
assert mode in ('exclusive', 'shared', 'outside')
expected = mode == 'exclusive'
assert exclusive_graphical_login() == expected, (mode, os.getpid())
if not expected:
    before = subprocess.check_output(['systemctl', '--user', 'show',
        'xdg-desktop-portal.service', '-p', 'MainPID', '-p', 'ActiveState'])
    lifecycle = PortalSession()
    lifecycle.start()  # Must leave shared services alone.
    assert not lifecycle.owned
    lifecycle.owned = True  # Exercise the final guard even for a prior owner.
    lifecycle.close()
    assert subprocess.check_output(['systemctl', '--user', 'show',
        'xdg-desktop-portal.service', '-p', 'MainPID', '-p', 'ActiveState']) == before
print('PASS: real logind lifecycle guard:', mode)
