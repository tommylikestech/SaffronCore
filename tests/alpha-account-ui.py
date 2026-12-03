"""Drive the shipped account dialog; complete native polkit with the VM keyboard."""
from pathlib import Path
import sys,json
sys.path.insert(0,'/usr/share/saffroncore')
from welcome import SaffronCore
from accounts import AccountDialog
from gi.repository import GLib
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
mode=sys.argv[1]
app=SaffronCore();app.set_application_id('org.saffroncore.AlphaAccountsQA');app.register(None);app.activate();app.go('session')
dialog=AccountDialog(app.window,'standard' if mode=='standard' else 'password');dialog.present()
if mode=='standard':dialog.first.set_text('alphaempty');dialog.second.set_text('Alpha Everyday')
else:
    dialog.first.set_text('abc');dialog.second.set_text('abc');dialog.start()
    assert not dialog.busy and '4–256' in dialog.status.get_text()
    dialog.first.set_text('Test');dialog.second.set_text('Test')
def start():dialog.submit.emit('clicked');return False
def inspect():
    if not dialog.busy:
        result={'mode':mode,'message':dialog.status.get_text(),'button':dialog.submit.get_label()}
        Path('/var/tmp/alpha-account-result.json').write_text(json.dumps(result))
        return False
    return True
GLib.timeout_add(1200,start);GLib.timeout_add(2500,inspect)
app.run(['alpha-account-qa'])
