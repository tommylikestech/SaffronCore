#!/usr/bin/python3
"""Real session-bus ownership, limits and input validation in a disposable VM."""
import os
import time
from pathlib import Path
from gi.repository import Gio, GLib
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
def connection():
    return Gio.DBusConnection.new_for_address_sync(os.environ['DBUS_SESSION_BUS_ADDRESS'],
        Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,None,None)
a,b = connection(),connection()
def call(bus,name,args):
    return bus.call_sync('org.saffroncore.Productivity','/org/saffroncore/Productivity',
        'org.saffroncore.Productivity1',name,args,None,Gio.DBusCallFlags.NONE,3000,None)
def publish(bus,identifier='one',title='API validation',progress=.4,actions=None):
    return call(bus,'Publish',GLib.Variant('(ssssda{ss})',(identifier,title,'Native activity','document-save-symbolic',progress,actions or {})))
def rejected(callback,text):
    try:
        callback()
    except GLib.Error as error:
        assert text in str(error),error
    else:
        raise AssertionError('Invalid operation accepted')
try:
    for kw in (dict(identifier='../bad'),dict(title='bad\nline'),dict(title='x'*81),dict(progress=float('nan')),dict(progress=2),dict(actions={'one':'1','two':'2','three':'3'})):
        rejected(lambda:publish(a,**kw),'Rejected')
    publish(a)
    rejected(lambda:publish(a),'ten times')
    publish(b) # Same ID, different owning connection.
    call(b,'Withdraw',GLib.Variant('(s)',('one',)))
    publish(a,'two')
    rejected(lambda:publish(a,'three'),'Activity limit') # Attacker did not withdraw a's activity.
    time.sleep(.12)
    publish(a,progress=.9)
    print('PASS: real bus invalid fields/rate/owner isolation/two-activity limit and legitimate update')
finally:
    a.close_sync(None);b.close_sync(None)
