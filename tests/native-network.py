#!/usr/bin/python3
"""Actual NetworkManager disconnect/reconnect in a disposable active VM login.

Do not run on the host: this temporarily disconnects its existing Ethernet link.
No profile is created, changed or removed. The original connection is restored.
"""
from pathlib import Path
import json, subprocess, sys, time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else '/usr/share/saffroncore/native')
from network import Network
from gi.repository import GLib


def wait_for(predicate, seconds=50):
    context = GLib.MainContext.default()
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        while context.pending():
            context.iteration(False)
        if predicate():
            return
        time.sleep(.02)
    raise AssertionError('Network condition timed out')


def command(*args):
    return subprocess.check_output(args, text=True).strip()


events = []
model = Network(lambda: events.append(time.monotonic()))
original = None
try:
    wait_for(lambda: model.available and model.devices)
    original = next(d for d in model.devices if d['connected'])
    profile = next(p for p in original['profiles'] if p['uuid'] == original['active'])
    assert not profile['requires_auth']
    fields = 'connection.id,connection.uuid,connection.type,connection.interface-name,connection.autoconnect,connection.permissions,802-3-ethernet,802-1x,ipv4,ipv6,proxy'
    before = command('nmcli', '-g', fields, 'connection', 'show', 'uuid', original['active'])
    assert original['ipv4']['addresses'] and original['ipv4']['dns']
    assert not model.disconnect(original['path'], 'stale-confirmation')
    assert not model.connect('/invalid/device', profile['path'])
    assert model.operation is None
    assert model.disconnect(original['path'], original['active'])
    assert not model.disconnect(original['path'], original['active']), 'Must not enqueue concurrent actions'
    wait_for(lambda: model.operation is None)
    assert not model.error, model.error
    wait_for(lambda: not next(d for d in model.devices if d['path'] == original['path'])['active'])
    disconnected = next(d for d in model.devices if d['path'] == original['path'])
    assert not disconnected['ipv4']['addresses'], disconnected
    assert command('nmcli', '-g', 'GENERAL.STATE', 'device', 'show', original['name']).startswith('30 ')
    assert model.connect(original['path'], profile['path'])
    wait_for(lambda: model.operation is None)
    assert not model.error, model.error
    wait_for(lambda: next(d for d in model.devices if d['path'] == original['path'])['connected'])
    current = next(d for d in model.devices if d['path'] == original['path'])
    assert current['active'] == original['active']
    # Observe restoration through an independent client. Dynamic lease timing
    # can differ, so compare connection settings, not runtime addresses.
    assert command('nmcli', '-g', 'connection.uuid', 'connection', 'show', 'uuid', original['active']) == original['active']
    assert command('nmcli', '-g', 'GENERAL.STATE', 'device', 'show', original['name']).startswith('100 ')
    assert command('nmcli', '-g', fields, 'connection', 'show', 'uuid', original['active']) == before
    print(json.dumps({'device': original['name'], 'disconnected': disconnected['status'],
                      'restored': current['status'], 'ipv4': current['ipv4'], 'events': len(events)}, indent=2))
    print('PASS: actual Ethernet disconnect/reconnect, state/IP updates, stale-confirmation rejection and single-operation bound')
finally:
    model.close()
    assert not model.handlers and not model.watched and not model.timer and model.operation is None
    if original:
        active = command('nmcli', '-g', 'GENERAL.CON-UUID', 'device', 'show', original['name'])
        if active != original['active']:
            subprocess.run(['nmcli', '--wait', '30', 'connection', 'up', 'uuid', original['active'],
                            'ifname', original['name']], check=True, timeout=35)
    print('Closed the model and restored the original connection.')
