#!/usr/bin/python3
"""Real installed status reads plus a controlled slow-read UI race in a VM."""
from pathlib import Path
import json,subprocess,sys,threading,time
from unittest.mock import patch
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
sys.path[:0]=['/usr/share/saffroncore','/usr/share/saffroncore-recovery-update']
import update_app as updates
from gi.repository import Adw,GLib

app=Adw.Application(application_id='org.saffroncore.UpdateStartupQA')
app.register(None)
window=Adw.ApplicationWindow(application=app)

def settle(pages):
    deadline=time.monotonic()+12
    while pages._startup_pending and time.monotonic()<deadline:
        while GLib.MainContext.default().pending():GLib.MainContext.default().iteration(False)
        time.sleep(.005)
    assert not pages._startup_pending

pages=updates.UpdatePages(window)
settle(pages)
version=subprocess.check_output(['dpkg-query','-W','-f=${Version}','saffroncore-desktop'],text=True)
assert pages.installed_label.get_text()=='SaffronCore '+version+' is installed'
assert not pages.busy and pages.candidate is None
assert not pages.install_button.get_visible() and not pages.cancel_button.get_visible()
assert not pages.package_install.get_visible()
print('PASS: actual local metadata loads without checking, preparing, installing or restarting')

original=updates.run
entered=threading.Event();release=threading.Event();calls=[]
def delayed(arguments,privileged=False,timeout=None):
    calls.append((arguments,privileged,timeout))
    if arguments==[updates.HELPER,'status']:
        entered.set()
        assert release.wait(2),'QA read gate expired'
        return json.dumps({'phase':'complete','message':'Old status from the controlled slow read'})
    return original(arguments,privileged,timeout)
try:
    with patch.object(updates,'run',side_effect=delayed):
        pages=updates.UpdatePages(window)
        assert entered.wait(1)
        assert pages._startup_pending and not pages.busy
        progressed=[]
        GLib.idle_add(lambda: (progressed.append(True),False)[1])
        while GLib.MainContext.default().pending():GLib.MainContext.default().iteration(False)
        assert progressed,'Slow status blocked the GTK event loop'
        pages.invalidate();expected=pages.system_message.get_text()
        release.set();settle(pages)
        assert pages.system_message.get_text()==expected
        assert pages.candidate is None and not pages.install_button.get_visible()
finally:release.set()
assert len(calls)==2 and all(not privileged and timeout==5 for _,privileged,timeout in calls)
print('PASS: slow local reads leave GTK responsive and cannot overwrite a newer source/action status')

with patch.object(updates,'HELPER','/var/tmp/saffroncore-intentionally-missing-startup-helper'):
    pages=updates.UpdatePages(window);settle(pages)
    assert not pages.busy and not pages.install_button.get_visible()
    assert pages.installed_label.get_text()=='SaffronCore '+version+' is installed'
try:
    updates.run([sys.executable,'-c','import time;time.sleep(1)'],timeout=.05)
    raise AssertionError('Local command deadline was not enforced')
except subprocess.TimeoutExpired:pass
print('PASS: missing local status helper and bounded subprocess timeout fail without enabling installation')
window.close();app.quit()
