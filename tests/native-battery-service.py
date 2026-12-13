#!/usr/bin/python3
"""Observe real UPower loss/recovery; external disposable-VM QA controls the service.

The record file exposes ready -> unavailable -> recovered for that orchestration.
This VM has no physical battery; numerical battery formatting is tested separately.
"""
from pathlib import Path
import json, os, sys
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
assert os.getuid() != 0
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else '/usr/share/saffroncore/native')
from services import Services
from gi.repository import GLib
record = Path(sys.argv[2])
assert not record.exists(), 'Use a new QA record path'
events = []
phase = 'starting'
loop = GLib.MainLoop()
model = None
refreshed = None
error = None

def changed():
    global phase, error, refreshed
    try:
        data = model.battery_data.copy()
        if phase == 'starting' and data['available']:
            assert not data['present'], 'This fixture expects the battery-free VM'
            assert data['label'] == 'Battery not detected', data
            phase = 'ready'
        elif phase == 'ready' and not data['available']:
            assert not data['present'] and data['label'] == 'Battery information unavailable', data
            phase = 'refreshing'
            # Reopening/refreshing Home while activation is blocked must keep
            # watching the real service, not leave a permanently missing proxy.
            refreshed = Services(changed, network=False, audio=False)
        elif phase == 'refreshing' and refreshed.battery is not None:
            assert not refreshed.battery_data['available']
            assert not refreshed.error, refreshed.error
            phase = 'unavailable'
        elif phase == 'unavailable' and data['available'] and refreshed.battery_data['available']:
            assert not data['present'] and data['label'] == 'Battery not detected', data
            assert refreshed.battery_data == data and not refreshed.error
            phase = 'recovered'
            loop.quit()
        if len(events) < 32:
            events.append({'phase':phase, 'battery':data,
                           'refreshed':refreshed.battery_data.copy() if refreshed else None})
        record.write_text(json.dumps({'phase':phase, 'events':events},indent=2))
        record.chmod(0o600)
    except Exception as failure:
        error = failure
        loop.quit()

model = Services(changed, network=False, audio=False)
assert not model.battery_data['available'] and not model.battery_data['present']
timer = GLib.timeout_add_seconds(40, lambda: (loop.quit(), False)[1])
try:
    loop.run()
    if error:
        raise error
    assert phase == 'recovered', (phase, events)
    for item in (model, refreshed):
        assert item.nm is None and item.monitor is None and not item.commands.jobs
    print('PASS: real UPower loss, refresh while activation is blocked, and recovery update both models without fabricated power data, idle polling, audio processes or NetworkManager discovery')
finally:
    GLib.source_remove(timer)
    model.close()
    assert not model.handlers
    if refreshed:
        refreshed.close()
        assert not refreshed.handlers
