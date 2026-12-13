#!/usr/bin/python3
"""Interactive real portal QA in a disposable VM; no mocked backend."""
import json
import os
from pathlib import Path
import sys
import subprocess
from gi.repository import Gio, GLib
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
loop = GLib.MainLoop()
mode = sys.argv[1]
events = []
session = None
timed_out = False
def call(interface, method, signature, args):
    answer = bus.call_sync('org.freedesktop.portal.Desktop','/org/freedesktop/portal/desktop',
        interface,method,GLib.Variant(signature,args),None,Gio.DBusCallFlags.NONE,10000,None)
    print(method, answer.unpack(), flush=True)
    return answer.unpack()
def response(_bus,_sender,_path,_iface,_signal,parameters):
    global session
    code, result = parameters.unpack()
    events.append({'request':_path,'code':code,'result':result})
    print(json.dumps(events[-1]),flush=True)
    if mode == 'screencast' and code == 0 and 'session_handle' in result:
        session = result['session_handle']
        call('org.freedesktop.portal.ScreenCast','SelectSources','(oa{sv})',
             (session,{'types':GLib.Variant('u',1),'multiple':GLib.Variant('b',False)}))
    elif mode == 'screencast' and code == 0 and 'streams' not in result:
        call('org.freedesktop.portal.ScreenCast','Start','(osa{sv})',(session,'',{}))
    else:
        if code == 0 and 'streams' in result:
            answer, descriptors = bus.call_with_unix_fd_list_sync(
                'org.freedesktop.portal.Desktop','/org/freedesktop/portal/desktop',
                'org.freedesktop.portal.ScreenCast','OpenPipeWireRemote',
                GLib.Variant('(oa{sv})',(session,{})),None,Gio.DBusCallFlags.NONE,
                5000,None,None)
            descriptor = descriptors.get(answer.unpack()[0])
            try:
                stream = result['streams'][0][0]
                subprocess.run(['gst-launch-1.0','-q','pipewiresrc',f'fd={descriptor}',
                    f'path={stream}','num-buffers=1','!','videoconvert','!','pngenc',
                    '!','filesink','location=/var/tmp/native-portal-frame.png'],
                    pass_fds=(descriptor,),check=True,timeout=15)
                events[-1]['captured_frame'] = True
            except (OSError, subprocess.SubprocessError) as error:
                events[-1]['capture_error'] = str(error)
                print('FAIL: '+str(error), flush=True)
            finally:
                os.close(descriptor)
        if session:
            try:
                bus.call_sync('org.freedesktop.portal.Desktop',session,'org.freedesktop.portal.Session',
                    'Close',None,None,Gio.DBusCallFlags.NONE,5000,None)
            except GLib.Error:
                if code == 0:
                    raise
                # Cancellation already destroys the backend session.
        loop.quit()
bus.signal_subscribe('org.freedesktop.portal.Desktop','org.freedesktop.portal.Request',
    'Response',None,None,Gio.DBusSignalFlags.NONE,response)
if mode == 'file':
    call('org.freedesktop.portal.FileChooser','OpenFile','(ssa{sv})',
         ('','SaffronCore portal test',{'multiple':GLib.Variant('b',False)}))
elif mode == 'screencast':
    call('org.freedesktop.portal.ScreenCast','CreateSession','(a{sv})',
         ({'session_handle_token':GLib.Variant('s','saffroncoreqa'+str(os.getpid()))},))
else:
    raise ValueError(mode)
def timeout():
    global timed_out
    timed_out = True
    print('FAIL: no user response within 45 seconds',flush=True)
    loop.quit()
    return False
GLib.timeout_add_seconds(45,timeout)
loop.run()
Path('/var/tmp/native-portal-'+mode+'.json').write_text(json.dumps(events,indent=2)+'\n')
assert events, 'Portal did not respond'
assert not timed_out, 'Portal interaction timed out'
assert not any('capture_error' in event for event in events), 'Granted stream did not supply a frame'
