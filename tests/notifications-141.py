"""Exercise the real Shell tray in a disposable, logged-in QEMU desktop."""
import json, time
from pathlib import Path
from gi.repository import Gio, GLib
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
s=Gio.Settings.new('org.gnome.shell.extensions.saffroncore')
interface=Gio.Settings.new('org.gnome.desktop.interface')
notifications=Gio.Settings.new('org.gnome.desktop.notifications')
original=[(obj,key,obj.get_value(key)) for obj,keys in [(s,['show-productivity-bar','productivity-notifications','productivity-position','focus-until']), (interface,['enable-animations']), (notifications,['show-banners'])] for key in keys]
def call(name,path,interface,method,args=None):
    return bus.call_sync(name,path,interface,method,args,None,Gio.DBusCallFlags.NONE,3000,None)
def fixture(method,args=None):return call('org.saffroncore.NotificationFixture','/org/saffroncore/NotificationFixture','org.saffroncore.NotificationFixture',method,args)
def read():return json.loads(call('org.gnome.Shell','/org/saffroncore/TestProbe','org.saffroncore.TestProbe','Read').unpack()[0])
def wait(test,timeout=3):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        value=read()
        if test(value):return value
        time.sleep(.025)
    raise AssertionError(value)
def send(title='QA notification',urgency=1,replace=0):return fixture('Send',GLib.Variant('(ssyu)',(title,'A native notification with its original actions.',urgency,replace))).unpack()[0]
def clear():fixture('Clear');wait(lambda v:v['notificationState']==0);time.sleep(.1)
def settle():Gio.Settings.sync();time.sleep(.2)
report={}
try:
    s.set_boolean('show-productivity-bar',True);s.set_boolean('productivity-notifications',True)
    s.set_int64('focus-until',0);interface.set_boolean('enable-animations',True)
    notifications.set_boolean('show-banners',True);settle();clear()
    send()
    frames=[]
    for i in range(22):frames.append(read());time.sleep(.025)
    assert any(v['notificationActive'] and 0 < v['notificationScale'][1] < .999 for v in frames),frames
    assert frames[-1]['notificationState']==2 and frames[-1]['notificationNativeActions']==1,frames[-1]
    assert frames[-1]['notificationStyled'] and not frames[-1]['bar'],frames[-1]
    report['arrival-scale-samples']=[v['notificationScale'] for v in frames if v['notificationActive']]
    # Let GNOME's own timeout initiate the retreat instead of forcibly withdrawing it.
    frames=[];end=time.monotonic()+9
    while time.monotonic()<end:
        v=read();frames.append(v)
        if v['notificationState']==0:break
        time.sleep(.025)
    assert any(v['notificationState']==3 and v['notificationScale'][1]<.999 for v in frames),frames[-1]
    assert frames[-1]['notificationState']==0 and not frames[-1]['notificationActive'],frames[-1]
    report['retreat-scale-samples']=[v['notificationScale'] for v in frames if v['notificationState']==3]
    for position in ['left','center','right']:
        s.set_string('productivity-position',position);settle();send(position);v=wait(lambda v:v['notificationState']==2)
        x,y,w,h=v['notificationBounds'];assert y==6 and w<=400,(position,v)
        assert (x<20 if position=='left' else 400<x<500 if position=='center' else x>850),(position,v)
        clear()
    report['positions']='left, center, right'
    notifications.set_boolean('show-banners',False);settle();send('DND normal');time.sleep(.4)
    assert not read()['notificationActive'] and read()['notificationState']==0
    clear();notifications.set_boolean('show-banners',True);settle()
    s.set_int64('focus-until',int(time.time())+60);settle();send('Focus normal');time.sleep(.4)
    assert not read()['notificationActive'] and read()['notificationState']==0
    clear();s.set_int64('focus-until',0);settle()
    report['privacy']='Do Not Disturb and Focus retain native suppression'
    s.set_boolean('productivity-notifications',False);settle();send('Native fallback');v=wait(lambda v:v['notificationState']==2)
    assert not v['notificationActive'] and not v['notificationStyled'];clear()
    s.set_boolean('productivity-notifications',True);s.set_boolean('show-productivity-bar',False);settle();send('Bar disabled');v=wait(lambda v:v['notificationState']==2)
    assert not v['notificationActive'] and not v['notificationStyled'];clear()
    report['fallback']='Native banners when customization or bar is disabled'
    s.set_boolean('show-productivity-bar',True);interface.set_boolean('enable-animations',False);settle()
    send('Reduced motion');v=wait(lambda v:v['notificationState']==2)
    assert v['notificationScale']==[1,1] and v['notificationStyled'];clear()
    report['reduced-motion']='No transitional scale remains'
    interface.set_boolean('enable-animations',True);settle()
    first=send('First');send('Replaced',replace=first);v=wait(lambda v:v['notificationState']==2)
    assert v['notificationTitle']=='Replaced';clear()
    report['replacement']='Replaces current banner without losing tray state'
    send('Disable extension');wait(lambda v:v['notificationState']==2)
    call('org.gnome.Shell.Extensions','/org/gnome/Shell/Extensions','org.gnome.Shell.Extensions','DisableExtension',GLib.Variant('(s)',('saffroncore@saffroncore.local',)))
    v=read();assert v['notificationScale']==[1,1] and not v['notificationStyled'];clear()
    call('org.gnome.Shell.Extensions','/org/gnome/Shell/Extensions','org.gnome.Shell.Extensions','EnableExtension',GLib.Variant('(s)',('saffroncore@saffroncore.local',)))
    time.sleep(.3);send('Enabled again');v=wait(lambda v:v['notificationState']==2)
    assert v['notificationStyled'];clear()
    report['extension-lifecycle']='Native tray restored on disable; subsequent banner works on enable'
    print(json.dumps(report,indent=2))
finally:
    fixture('Clear')
    for obj,key,value in original:obj.set_value(key,value)
    Gio.Settings.sync()
