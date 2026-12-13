#!/usr/bin/python3
"""Real temporary NetworkManager profile lifecycle in disposable QEMU only."""
from pathlib import Path
import os, subprocess, sys, time, uuid
assert os.getuid() == 0
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
sys.path.insert(0, '/usr/share/saffroncore/native')
from network import Network
from gi.repository import GLib


def command(*args):
    return subprocess.check_output(args, text=True).strip()


def wait_for(predicate):
    context = GLib.MainContext.default()
    deadline = time.monotonic()+8
    while time.monotonic() < deadline:
        while context.pending():
            context.iteration(False)
        if predicate():
            return
        time.sleep(.02)
    raise AssertionError('Profile lifecycle update did not arrive')


model = Network(lambda: None)
ident = str(uuid.uuid4())
created = False
try:
    wait_for(lambda: model.devices)
    device = model.devices[0]['name']
    command('nmcli', 'connection', 'add', 'save', 'no', 'type', 'ethernet',
            'ifname', device, 'con-name', 'SaffronCore QA temporary network',
            'connection.uuid', ident, 'connection.autoconnect', 'no')
    created = True
    def profile():
        return next((p for d in model.devices for p in d['profiles'] if p['uuid'] == ident), None)
    wait_for(lambda: profile() is not None)
    command('nmcli', 'connection', 'modify', '--temporary', 'uuid', ident,
            'connection.id', 'SaffronCore QA renamed network')
    wait_for(lambda: profile()['name'] == 'SaffronCore QA renamed network')
    command('nmcli', 'connection', 'delete', 'uuid', ident)
    created = False
    wait_for(lambda: profile() is None)
    assert model.operation is None
    print('PASS: actual temporary profile addition, rename and removal update the model without Refresh or polling')
finally:
    if created:
        command('nmcli', 'connection', 'delete', 'uuid', ident)
    model.close()
    print('Removed temporary QA profile and closed the observer.')
