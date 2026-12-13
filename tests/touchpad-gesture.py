#!/usr/bin/python3
"""Send a real two-finger libinput gesture through a disposable QEMU's uinput."""
import ctypes as C
from pathlib import Path
import subprocess
import sys
import time

assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
direction = int(sys.argv[1])
assert direction in (-1, 1)
vertical = len(sys.argv) > 2 and sys.argv[2] == 'vertical'
fingers = 3 if vertical else 2
if '--fingers' in sys.argv:
    fingers = int(sys.argv[sys.argv.index('--fingers') + 1])
    assert fingers in (2,3,4)
touch_code = {2:333,3:334,4:335}[fingers]
hold_mid = float(sys.argv[sys.argv.index('--hold-mid') + 1]) if '--hold-mid' in sys.argv else 0
assert 0 <= hold_mid <= 10
subprocess.run(['modprobe', 'uinput'], check=True)
ev = C.CDLL('libevdev.so.2')
ev.libevdev_new.restype = C.c_void_p
ev.libevdev_set_name.argtypes = [C.c_void_p, C.c_char_p]
ev.libevdev_enable_property.argtypes = [C.c_void_p, C.c_uint]
ev.libevdev_enable_event_code.argtypes = [C.c_void_p, C.c_uint, C.c_uint, C.c_void_p]
ev.libevdev_uinput_create_from_device.argtypes = [C.c_void_p, C.c_int, C.POINTER(C.c_void_p)]
ev.libevdev_uinput_write_event.argtypes = [C.c_void_p, C.c_uint, C.c_uint, C.c_int]
ev.libevdev_uinput_destroy.argtypes = [C.c_void_p]
ev.libevdev_free.argtypes = [C.c_void_p]

class Abs(C.Structure):
    _fields_ = [(name, C.c_int) for name in ('value', 'minimum', 'maximum', 'fuzz', 'flat', 'resolution')]

device = ev.libevdev_new()
ev.libevdev_set_name(device, b'SaffronCore disposable QA touchpad')
for prop in (0, 2):assert ev.libevdev_enable_property(device, prop) == 0
for code in (272, 325, 328, 330, 333, 334, 335):
    assert ev.libevdev_enable_event_code(device, 1, code, None) == 0
for code, maximum, resolution in ((0, 1600, 10), (1, 1000, 10), (47, 4, 0), (53, 1600, 10), (54, 1000, 10), (57, 65535, 0)):
    value = Abs(0, 0, maximum, 0, 0, resolution)
    assert ev.libevdev_enable_event_code(device, 3, code, C.byref(value)) == 0
ui = C.c_void_p()
assert ev.libevdev_uinput_create_from_device(device, -2, C.byref(ui)) == 0

def event(kind, code, value):
    assert ev.libevdev_uinput_write_event(ui, kind, code, value) == 0

try:
    time.sleep(2)
    event(1, 330, 1);event(1, touch_code, 1)
    for slot in range(fingers):
        event(3, 47, slot);event(3, 57, slot + 10)
        event(3, 53, 800 + slot * 100);event(3, 54, 500)
    event(3, 0, 800);event(3, 1, 500);event(0, 0, 0)
    for step in range(1, 31):
        if step == 16 and hold_mid:
            Path('/var/tmp/saffroncore-gesture-midpoint').touch()
            time.sleep(hold_mid)
        for slot in range(fingers):
            event(3, 47, slot)
            event(3, 54 if vertical else 53, (500 if vertical else 800 + slot * 100) + direction * step * (14 if vertical else 18))
        event(3, 1 if vertical else 0, (500 if vertical else 800) + direction * step * (14 if vertical else 18));event(0, 0, 0);time.sleep(.016)
    for slot in range(fingers):event(3, 47, slot);event(3, 57, -1)
    event(1, 330, 0);event(1, touch_code, 0);event(0, 0, 0)
    time.sleep(.5)
finally:
    ev.libevdev_uinput_destroy(ui);ev.libevdev_free(device)
