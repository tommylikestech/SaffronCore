#!/usr/bin/python3
"""Exercise bounded decoding with real GLib notification variants."""
from ctypes import CDLL
CDLL('libgtk4-layer-shell.so.0')
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Gtk4LayerShell', '1.0')
from gi.repository import GLib
from pathlib import Path
import sys, tracemalloc
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/
    'packages/saffroncore-native-session/root/usr/share/saffroncore/native'))
sys.path.insert(0, '/usr/share/saffroncore/native')
from notifications import bounded_messages

items = [{'id': GLib.Variant('u', 1), 'body': GLib.Variant('s', 'A'*2200000)}]
items += [{'id': GLib.Variant('u', index), 'summary': GLib.Variant('s', 'Task'),
           'actions': GLib.Variant('a{ss}', {'done': 'Done'})} for index in range(2, 82)]
reply = GLib.Variant('(aa{sv})', (items,))
tracemalloc.start()
decoded = bounded_messages(reply)
_, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
assert len(decoded) == 50
assert decoded[0]['id'] == 1 and decoded[0]['actions'] == {}
assert 'too large' in decoded[0]['summary']
assert len(decoded[0]['body']) < 200
assert decoded[1]['actions'] == {'done': 'Done'}
assert peak < 1024*1024, peak  # No Python copy of the 2.2 MB body.
assert bounded_messages(GLib.Variant('(aa{sv})', ([],))) == []
print(f'PASS: real GLib decoding caps rows, preserves oversized-message dismissal and ordinary actions, and uses {peak} peak traced Python bytes')
