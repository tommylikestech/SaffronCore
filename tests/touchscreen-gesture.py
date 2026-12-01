#!/usr/bin/python3
"""Send a real touchscreen swipe through a disposable QEMU guest's uinput."""
import ctypes as C
from pathlib import Path
import subprocess, sys, time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
direction=int(sys.argv[1]);assert direction in (-1,1)
subprocess.run(['modprobe','uinput'],check=True)
ev=C.CDLL('libevdev.so.2');ev.libevdev_new.restype=C.c_void_p
for name,args in [('set_name',[C.c_void_p,C.c_char_p]),('enable_property',[C.c_void_p,C.c_uint]),('enable_event_code',[C.c_void_p,C.c_uint,C.c_uint,C.c_void_p]),('uinput_create_from_device',[C.c_void_p,C.c_int,C.POINTER(C.c_void_p)]),('uinput_write_event',[C.c_void_p,C.c_uint,C.c_uint,C.c_int]),('uinput_destroy',[C.c_void_p]),('free',[C.c_void_p])]:getattr(ev,'libevdev_'+name).argtypes=args
class Abs(C.Structure):_fields_=[(n,C.c_int) for n in ('value','minimum','maximum','fuzz','flat','resolution')]
device=ev.libevdev_new();ev.libevdev_set_name(device,b'SaffronCore disposable QA touchscreen')
assert ev.libevdev_enable_property(device,1)==0
assert ev.libevdev_enable_event_code(device,1,330,None)==0
for code,maximum in [(0,1280),(1,800),(47,9),(53,1280),(54,800),(57,65535)]:
    a=Abs(0,0,maximum,0,0,10 if code in (0,1,53,54) else 0)
    assert ev.libevdev_enable_event_code(device,3,code,C.byref(a))==0
ui=C.c_void_p();assert ev.libevdev_uinput_create_from_device(device,-2,C.byref(ui))==0
def event(kind,code,value):assert ev.libevdev_uinput_write_event(ui,kind,code,value)==0
try:
    time.sleep(2);start=980 if direction==-1 else 280
    event(3,47,0);event(3,57,10);event(1,330,1)
    for code,value in [(0,start),(1,500),(53,start),(54,500)]:event(3,code,value)
    event(0,0,0)
    for step in range(1,31):
        x=start+direction*step*23;event(3,0,x);event(3,53,x);event(0,0,0);time.sleep(.016)
    event(3,57,-1);event(1,330,0);event(0,0,0);time.sleep(.5)
finally:ev.libevdev_uinput_destroy(ui);ev.libevdev_free(device)
