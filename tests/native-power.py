#!/usr/bin/python3
"""Real power-profile changes in the disposable session, restoring its policy."""
from pathlib import Path
import subprocess,sys,time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
sys.path.insert(0,sys.argv[1] if len(sys.argv)>1 else '/usr/share/saffroncore/native')
from gi.repository import GLib
from services import Services, value

def command(*args):
    return subprocess.check_output(args,text=True).strip()

def wait_for(predicate,seconds=8):
    loop=GLib.MainLoop()
    deadline=time.monotonic()+seconds
    passed=[];errors=[]
    def tick():
        try:
            if predicate():passed.append(True);loop.quit();return False
        except Exception as error:
            errors.append(error);loop.quit();return False
        if time.monotonic()>deadline:loop.quit();return False
        return True
    GLib.timeout_add(20,tick)
    loop.run()
    assert passed,errors or 'Power operation did not finish'

original=command('powerprofilesctl','get')
model=Services(lambda:None,network=False,audio=False)
try:
    wait_for(lambda:model.profiles() and model.battery and model.battery.get_name_owner())
    assert model.nm is None and model.monitor is None and not model.commands.jobs
    model.refresh_audio()
    assert not model.commands.jobs and model.monitor is None
    for name in ('power-saver','balanced'):
        assert name in model.profiles()
        model.set_profile(name)
        wait_for(lambda:not model.power_busy)
        assert not model.error,model.error
        wait_for(lambda:value(model.power,'ActiveProfile')==name)
        assert command('powerprofilesctl','get')==name
    for name in ['power-saver','balanced']*20+['power-saver']:
        model.set_profile(name)
    wait_for(lambda:not model.power_busy and model.power_pending is None and value(model.power,'ActiveProfile')=='power-saver')
    assert command('powerprofilesctl','get')=='power-saver'
    model.set_profile('unsupported-mode')
    assert not model.power_busy and model.power_pending is None
    print('PASS: actual supported power-mode changes and bounded latest-choice handling; unsupported modes ignored')
    print('PASS: on-demand power model starts no audio process or NetworkManager client; real UPower status:',model.battery_data)
finally:
    model.close()
    if command('powerprofilesctl','get')!=original:
        command('powerprofilesctl','set',original)
    assert not model.handlers and model.power_pending is None
    print('Restored original power profile and disconnected model callbacks.')
