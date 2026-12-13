#!/usr/bin/python3
"""Exercise real Home settings navigation and the shipped GNOME panel inventory."""
from pathlib import Path
import subprocess,sys
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
sys.path.insert(0,'/usr/share/saffroncore')
from device_settings import ENTRIES, matching_entries
from preferences import matches
from welcome import SaffronCore
from gi.repository import GLib

available=set(subprocess.check_output(['gnome-control-center','--list'],text=True).split('Available panels:')[1].split())
assert {args[0] for *_,args in ENTRIES}==available, available-{args[0] for *_,args in ENTRIES}
app=SaffronCore();app.set_application_id('org.saffroncore.DeviceSettingsQA');app.register(None);app.activate()
app.go('devices');calls=[];app.launch=calls.append
for *_,args in ENTRIES:
    assert not app.device_rows[args].get_use_markup()
    app.device_rows[args].emit('activated')
assert calls==[['gnome-control-center',*args] for *_,args in ENTRIES]
for query,target in [('users password',('system','users')),('printer',('printers',)),('vpn',('network',)),('wifi',('wifi',)),('wi-fi',('wifi',)),('fingerprint',('system','users')),('language',('system','region')),('camera',('privacy',)),('remote login',('system','remote-desktop')),('default applications',('applications',))]:
    assert 'devices' in matches(query),query
    app.device_search.set_text(query);app.filter_device_settings()
    assert app.device_rows[target].get_visible(),query
    assert all(row.get_visible()==(args in matching_entries(query)) for args,row in app.device_rows.items())
    calls.clear();app.open_first_device_setting();assert calls
app.find_settings.set_text('wifi');app.filter_preferences();app.open_first_match()
assert app.stack.get_visible_child_name()=='devices'
assert [args for args,row in app.device_rows.items() if row.get_visible()]==[('wifi',)]
app.device_search.set_text('no-such-setting');app.filter_device_settings()
assert app.device_no_matches.get_visible() and not any(row.get_visible() for row in app.device_rows.values())
app.device_search.set_text('');app.filter_device_settings()
assert all(row.get_visible() for row in app.device_rows.values())
for query,target in [('keyboard',('keyboard',)),('sound',('sound',)),('display',('display',))]:
    calls.clear();app.device_search.set_text(query);app.open_first_device_setting()
    assert calls==[['gnome-control-center',*target]],(query,calls)
calls.clear();app.device_search.set_text('no-such-setting');app.open_first_device_setting()
assert not calls
print(f'PASS: all {len(available)} native panels and {len(ENTRIES)} direct entries; actual row activation, search, no-results and recovery')
app.quit()
