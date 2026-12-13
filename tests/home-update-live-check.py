#!/usr/bin/python3
"""Read-only signed-feed check through the real Home button in a QA VM."""
from pathlib import Path
import json,sys,tempfile,time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
sys.path[:0]=['/usr/share/saffroncore','/usr/share/saffroncore-recovery-update']
from welcome import SaffronCore
from gi.repository import GLib
app=SaffronCore();app.set_application_id('org.saffroncore.HomeLiveCheckQA');app.register(None);app.activate()
app.go('updates');pages=app.update_pages()
def settle(predicate,seconds):
    deadline=time.monotonic()+seconds
    while predicate() and time.monotonic()<deadline:
        while GLib.MainContext.default().pending():GLib.MainContext.default().iteration(False)
        time.sleep(.01)
    assert not predicate(),'Read-only check timed out'
settle(lambda:pages._startup_pending,12)
assert pages.candidate is None and not pages.install_button.get_visible()
with tempfile.TemporaryDirectory(prefix='saffroncore-home-check-') as directory:
    pages.settings_file=Path(directory)/'settings.json'
    assert not hasattr(pages,'url') and not hasattr(pages,'token')
    assert [pages.channel.get_model().get_item(i).get_string() for i in range(2)] == ['Stable','Beta']
    pages.settings_file.write_text('{"url":"https://invalid.invalid/releases.txt","token":"unused"}')
    pages.channel.set_selected(1)
    pages.check_button.emit('clicked')
    assert pages.busy
    settle(lambda:pages.busy,47)
    result={'message':pages.system_message.get_text(),'title':pages.system_status_title.get_text(),
        'candidate':pages.candidate,'install_visible':pages.install_button.get_visible(),
        'cancel_visible':pages.cancel_button.get_visible(),'channel':pages.channel.get_selected_item().get_string()}
    saved=json.loads(pages.settings_file.read_text())
    assert saved['channel']=='testing' and not {'url','token'} & saved.keys()
    assert 'up to date' in result['message'],result
    assert pages.candidate is None and not pages.install_button.get_visible()
    assert not pages.cancel_button.get_visible()
    print(json.dumps(result),flush=True)
app.quit()
