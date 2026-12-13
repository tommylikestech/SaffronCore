#!/usr/bin/python3
"""Login checks cannot install; preferences and notification actions remain intact."""
import json,sys,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,'/usr/share/saffroncore-recovery-update')
import update_notifier as notifier
from gi.repository import GLib

calls=[]
def output(args,**_kwargs):
    calls.append(args)
    if args[0]=='dpkg-query':return '2.0.0'
    assert args==['apt-get','--simulate','--with-new-pkgs','--no-remove','upgrade']
    return 'Inst example-app [1] (2 Debian:stable [amd64])\nInst saffroncore-home [2.0.0] (2.0.1 local [all])\n'
with patch.object(notifier.subprocess,'check_output',side_effect=output),patch.object(notifier,'check',return_value=({'version':'2.0.1'},b'fixture')):
    result=notifier.collect({'url':'https://invalid.invalid','channel':'invalid'})
    notifier.check.assert_called_once_with('stable')
    notifier.check.reset_mock()
    notifier.collect({'channel':'testing','url':'https://invalid.invalid'})
    notifier.check.assert_called_once_with('testing')
assert result=={'release':'2.0.1','packages':['example-app'],'errors':[]},result
with patch.object(notifier.subprocess,'check_output',side_effect=output),patch.object(notifier,'check',side_effect=RuntimeError('offline')):
    result=notifier.collect({})
assert result['packages']==['example-app'] and result['errors'] and result['release'] is None
app=notifier.UpdateNotifier();app.set_application_id('org.saffroncore.NotifierQA');app.register(None)
with patch.object(app,'send_notification') as send,patch.object(notifier,'preferences',return_value={}):
    app.hold();app.finish({'release':'2.0.1','packages':['example-app'],'errors':[]})
    assert send.call_count==1
with patch.object(app,'send_notification') as send,patch.object(notifier,'preferences',return_value={'check_on_login':False}):
    app.hold();app.finish({'release':'2.0.1','packages':[],'errors':[]});assert not send.called
with patch.object(notifier.subprocess,'Popen') as launch:
    app.review(None,GLib.Variant('s','packages'))
    assert launch.call_args.args[0]==['/usr/bin/saffroncore-system-update','--packages']
    app.review(None,GLib.Variant('s','reboot'));assert launch.call_count==1
app.quit()
print('PASS: signed-feed selection, cached package simulation, offline behavior, opt-out, notification construction and review-only actions')
