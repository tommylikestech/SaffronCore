#!/usr/bin/python3
"""Formatter edge cases plus actual service discovery in the installed QA session."""
import json
from pathlib import Path
import sys
sys.path.insert(0,'/usr/share/saffroncore/native')
from services import Services, battery_state
from gi.repository import GLib
assert battery_state(True,0,2,0)['label'] == '0%'
assert battery_state(True,100,4,0)['label'] == '100%'
assert battery_state(True,54.6,1,3660)['detail'] == 'Charging · 1h 1m until full'
assert battery_state(True,105,4,0)['label'] == '100%'
assert not battery_state(False,0,0,0)['present']
assert battery_state(False,0,0,0)['label'] == 'Battery not detected'
for present,percentage,available in ((False,0,False),(True,55,False),(None,0,True),
                                    (True,None,True),(True,float('nan'),True),(True,float('inf'),True)):
    result=battery_state(present,percentage,0,0,available=available)
    assert not result['available'] and not result['present'] and '%' not in result['label'],result
    assert result['label'] == 'Battery information unavailable'
loop=GLib.MainLoop()
service=Services(lambda: None)
def report():
    assert service.nm and service.nm.get_nm_running()
    data={'network':service.network(),'battery':service.battery_data,'audio':service.audio,'power_profiles':service.profiles()}
    print(json.dumps(data,indent=2))
    service.close()
    loop.quit()
    return False
GLib.timeout_add_seconds(2,report)
loop.run()
print('PASS: real service discovery and battery formatting; physical battery/Wi-Fi not certified')
