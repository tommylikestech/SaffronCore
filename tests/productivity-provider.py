#!/usr/bin/python3
"""Exercise real session D-Bus validation, action delivery and disconnect cleanup."""
from pathlib import Path
from gi.repository import Gio, GLib
import sys

bus = Gio.bus_get_sync(Gio.BusType.SESSION)
destination = 'org.saffroncore.Productivity'
path = '/org/saffroncore/Productivity'
interface = 'org.saffroncore.Productivity1'
events = []

def call(method, args):
    return bus.call_sync(destination, path, interface, method, args, None, Gio.DBusCallFlags.NONE, 3000, None)

def payload(identifier='fixture', title='Preparing your workspace', progress=.64, actions=None):
    return GLib.Variant('(ssssda{ss})', (identifier, title, 'Productivity integration test', 'document-save-symbolic', progress,
                        {'pause': 'Pause', 'open': 'Open'} if actions is None else actions))

if '--locked' in sys.argv:
    try:
        call('Publish', payload())
        raise AssertionError('Activity accepted while locked')
    except GLib.Error as error:
        assert 'locked' in str(error), error
    print('PASS: Productivity Bar refuses app publishing while locked')
    raise SystemExit(0)

for invalid in (payload(identifier='../bad'), payload(title='x'*81), payload(title='bad\nline'), payload(progress=2), payload(progress=float('nan')), payload(actions={'a':'A','b':'B','c':'C'})):
    try:
        call('Publish', invalid)
        raise AssertionError('Invalid payload accepted')
    except GLib.Error as error:
        assert 'Rejected' in str(error), error
print('PASS: invalid IDs, oversized text, progress and excess actions rejected', flush=True)
call('Publish', payload())
try:
    call('Publish', payload())
    raise AssertionError('Rate limit was not enforced')
except GLib.Error as error:
    assert 'ten times' in str(error), error
print('PASS: valid activity published and rate limiting enforced', flush=True)

def received(_bus, _sender, _path, _interface, _signal, parameters):
    activity, action = parameters.unpack()
    assert activity == 'fixture' and action in ('pause', 'open')
    events.append(action)
    Path('/var/tmp/saffroncore-provider-actions.txt').write_text('\n'.join(events))
    print('PASS: action returned to the publishing connection:', action, flush=True)

bus.signal_subscribe(destination, interface, 'ActionInvoked', path, None, Gio.DBusSignalFlags.NONE, received)
loop = GLib.MainLoop()
GLib.timeout_add_seconds(180, lambda: loop.quit() or GLib.SOURCE_REMOVE)
loop.run()
call('Withdraw', GLib.Variant('(s)', ('fixture',)))
