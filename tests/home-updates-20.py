#!/usr/bin/python3
"""Real integrated GTK pages with deterministic update backends; no disk changes."""
import json,sys,time
from pathlib import Path
from unittest.mock import patch
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
sys.path.insert(0,'/usr/share/saffroncore')
sys.path.insert(0,'/usr/share/saffroncore-recovery-update')
from welcome import SaffronCore
import update_app as updates
from gi.repository import GLib

app=SaffronCore();app.set_application_id('org.saffroncore.HomeUpdatesQA');app.register(None);app.activate()
app.go('updates');pages=app.update_pages()
until=time.monotonic()+12
while pages._startup_pending and time.monotonic()<until:
    while GLib.MainContext.default().pending():GLib.MainContext.default().iteration(False)
    time.sleep(.01)
assert not pages._startup_pending,'Local update status did not finish'
assert pages.window is app.window and len(app.get_windows())==1
assert not pages.install_button.get_visible() and not pages.package_install.get_visible()
pages.settings_file=Path('/var/tmp/saffroncore-ui-check-settings.json')
calls=[]
meta={'version':'2.0.1','sha256':'fixture','sequence':99}

def run(arguments,privileged=False):
    calls.append((arguments,privileged))
    if arguments==[updates.HELPER,'inspect']:
        return json.dumps({'version':'2.0.1','status':{'phase':'prepared'}})
    if '--check-packages' in arguments:
        return json.dumps({'packages':[{'name':'example-library','installed':'1.0','available':'1.1'},
                                      {'name':'example-app','installed':'2.0','available':'2.1'}]})
    return 'Finished'

def settle():
    until=time.monotonic()+5
    while pages.busy and time.monotonic()<until:
        while GLib.MainContext.default().pending():GLib.MainContext.default().iteration(False)
        time.sleep(.01)
    assert not pages.busy,'UI worker did not finish'
    assert not pages.system_progress.get_visible() and not pages.package_progress.get_visible()

with patch.object(updates,'run',side_effect=run),patch.object(updates,'download',return_value=meta):
    with patch.object(updates,'system_check',return_value={'candidate':None,'message':'SaffronCore is up to date.'}):
        pages.check_system();assert pages.busy and not pages.check_button.get_sensitive();settle()
        assert not pages.install_button.get_visible() and not calls
    with patch.object(updates,'system_check',return_value={'candidate':{'kind':'online','version':'2.0.1','meta':meta,'url':'https://example.org/releases.txt','channel':'stable'},'message':'SaffronCore 2.0.1 is available.'}):
        pages.check_system();settle()
        assert pages.install_button.get_visible() and pages.install_button.get_label().startswith('Download & prepare')
        assert not calls,'Checking must not install'
        pages.install_system();settle()
        assert any('--system-only' in args for args,_ in calls)
        assert not any('prepare-reboot' in args for args,_ in calls)
        assert pages.install_button.get_label()=='Restart & install 2.0.1'
        pages.cancel_update();settle()
        assert not pages.install_button.get_visible() and pages.system_status_title.get_text()=='Update cancelled'
    app.go('packages');assert len(app.get_windows())==1
    pages.check_packages();settle()
    assert pages.package_count==2 and pages.package_install.get_visible()
    assert pages.package_details.get_visible()
    assert len([pages.package_rows.get_row_at_index(i) for i in range(2) if pages.package_rows.get_row_at_index(i)])==2
    pages.install_packages();settle()
    assert not pages.package_install.get_visible() and not pages.package_details.get_visible()
    assert any('--packages-only' in args for args,_ in calls)
    with patch.object(updates,'run',side_effect=RuntimeError('Fixture connection failure')):
        pages.check_packages();settle()
        assert not pages.package_install.get_visible() and 'Fixture connection failure' in pages.package_message.get_text()
    many=[{'name':f'package-{n}','installed':'1','available':'2'} for n in range(101)]
    with patch.object(updates,'run',return_value=json.dumps({'packages':many})):
        pages.check_packages();settle()
        assert pages._package_shown==50 and pages.package_more.get_visible()
        assert pages.package_rows.get_row_at_index(50) is None
        pages.show_more_packages();assert pages._package_shown==100
        pages.show_more_packages();assert pages._package_shown==101 and not pages.package_more.get_visible()
    pages.busy=True;assert app.close_requested();pages.busy=False
assert not any('prepare-reboot' in args for args,_ in calls)
app.quit();pages.settings_file.unlink(missing_ok=True)
print('PASS: one Home window, checks do not install, checked release prepares without restarting, cancellation, package review/install, failure states and close guard')
