#!/usr/bin/python3
"""Exercise real session audio changes in a disposable QEMU guest, then restore."""
from pathlib import Path
import json, subprocess, sys, time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
sys.path.insert(0,sys.argv[1] if len(sys.argv)>1 else '/usr/share/saffroncore/native')
from gi.repository import GLib
from audio import Audio

def command(*args):
    return subprocess.check_output(args,text=True).strip()
def wait_for(predicate, seconds=8):
    loop=GLib.MainLoop()
    deadline=time.monotonic()+seconds
    passed=[]
    errors=[]
    def tick():
        try:
            if predicate():
                passed.append(True);loop.quit();return False
        except Exception as error:
            errors.append(error);loop.quit();return False
        if time.monotonic()>deadline:
            loop.quit();return False
        return True
    GLib.timeout_add(20,tick)
    loop.run()
    assert passed,errors or 'Audio operation did not finish'

model=Audio(lambda:None)
original={}
module=None
service_stopped=False
try:
    wait_for(lambda:model.available and not model.refreshing)
    original={kind:dict(model.selected(kind)) for kind in ('sink','source')}
    assert all(original.values())
    if len(original['sink']['levels'])==2:
        command('pactl','set-sink-volume',original['sink']['name'],'32768','16384')
        wait_for(lambda:model.selected('sink')['levels']==[32768,16384])
        model.action('sink','volume',model.selected('sink')['id'],60)
        wait_for(lambda:model.selected('sink')['volume']==60)
        left,right=model.selected('sink')['levels']
        assert abs(left-2*right)<=1,(left,right)
        print('PASS: changing the output level preserves an existing per-channel balance')
    for kind,percent in (('sink',37),('source',41)):
        model.action(kind,'volume',original[kind]['id'],percent)
        wait_for(lambda:model.selected(kind)['volume']==percent)
        model.action(kind,'mute',original[kind]['id'],True)
        wait_for(lambda:model.selected(kind)['muted'])
        actual=command('wpctl','get-volume','@DEFAULT_AUDIO_SINK@' if kind=='sink' else '@DEFAULT_AUDIO_SOURCE@')
        assert f'0.{percent}' in actual and '[MUTED]' in actual,actual
        model.action(kind,'mute',original[kind]['id'],False)
        wait_for(lambda:not model.selected(kind)['muted'])
    module=command('pactl','load-module','module-null-sink','sink_name=saffroncore_qa_audio','sink_properties=device.description=SaffronCore-QA-Audio')
    wait_for(lambda:any(item['name']=='saffroncore_qa_audio' for item in model.items['sink']))
    virtual=next(item for item in model.items['sink'] if item['name']=='saffroncore_qa_audio')
    model.action('sink','default',virtual['id'])
    wait_for(lambda:model.defaults['sink']=='saffroncore_qa_audio')
    assert command('pactl','get-default-sink')=='saffroncore_qa_audio'
    model.action('sink','default',original['sink']['id'])
    wait_for(lambda:model.defaults['sink']==original['sink']['name'])
    print('PASS: real output/input volume and mute, independent wpctl state, event-driven device discovery and default-output switching')
    command('pactl','unload-module',module)
    module=None
    wait_for(lambda:not any(item['name']=='saffroncore_qa_audio' for item in model.items['sink']))
    old_epoch=model.epoch
    command('systemctl','--user','stop','pipewire-pulse.socket','pipewire-pulse.service')
    service_stopped=True
    wait_for(lambda:not model.available and model.epoch>old_epoch)
    assert model.error and not model.pending and not model.action_busy
    model.action('sink','volume',original['sink']['id'],99)
    assert not model.pending,'An unavailable service accepted a stale device action'
    command('systemctl','--user','start','pipewire-pulse.socket','pipewire-pulse.service')
    service_stopped=False
    wait_for(lambda:model.available and not model.refreshing and model.selected('sink') and model.selected('source'),12)
    assert not model.error,model.error
    model.action('sink','volume',model.selected('sink')['id'],43)
    wait_for(lambda:model.selected('sink')['volume']==43)
    assert '0.43' in command('wpctl','get-volume','@DEFAULT_AUDIO_SINK@')
    print('PASS: real audio-service loss disables controls and rejects stale actions; reconnection discovers devices and accepts new changes')
finally:
    model.close()
    if service_stopped:
        command('systemctl','--user','start','pipewire-pulse.socket','pipewire-pulse.service')
    for kind,item in original.items():
        if item:
            command('pactl',f'set-default-{kind}',item['name'])
            command('pactl',f'set-{kind}-volume',item['name'],*map(str,item['levels']))
            command('pactl',f'set-{kind}-mute',item['name'],'1' if item['muted'] else '0')
    if module:
        command('pactl','unload-module',module)
    wait_for(lambda:not model.commands.jobs)
    print('Restored original output/input routing, channel volumes and mute state; removed the disposable audio device.')
