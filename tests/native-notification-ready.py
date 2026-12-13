#!/usr/bin/python3
"""Check actual notification ownership and bounded absence in a disposable VM."""
from pathlib import Path
import os, subprocess, sys, time
from gi.repository import Gio, GLib
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
assert os.getuid() != 0
helper = sys.argv[1] if len(sys.argv) > 1 else '/usr/share/saffroncore/native/notification_ready.py'
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
pid = bus.call_sync('org.freedesktop.DBus', '/org/freedesktop/DBus',
    'org.freedesktop.DBus', 'GetConnectionUnixProcessID',
    GLib.Variant('(s)', ('org.freedesktop.Notifications',)),
    GLib.VariantType.new('(u)'), Gio.DBusCallFlags.NONE, 1500, None).unpack()[0]

def check(expected, environment, args=()):
    started = time.monotonic()
    result = subprocess.run([*args, 'python3', helper], env=environment,
        capture_output=True, text=True, timeout=9)
    assert result.returncode == expected, result.stderr
    return time.monotonic() - started

check(0, dict(os.environ, MAINPID=str(pid)))
check(1, dict(os.environ, MAINPID=str(os.getpid())))
check(1, {key:value for key,value in os.environ.items() if key != 'MAINPID'})
elapsed = check(1, dict(os.environ, MAINPID=str(os.getpid())), ('dbus-run-session', '--'))
assert 4 <= elapsed <= 8, elapsed
print('PASS: real daemon ownership, wrong process/missing MAINPID rejection and bounded missing-name timeout', round(elapsed, 2))
