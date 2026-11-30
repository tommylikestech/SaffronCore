"""Run in a disposable guest. No package operations or network calls."""
import sys,json
from unittest.mock import patch
sys.path.insert(0,'/usr/share/saffroncore-recovery-update')
import update_app as u

current={'version':'1.3.0','status':{'phase':'complete'}}
def run(local,remote,desktop='1.3.0',updater='1.3.0',error=None):
    with patch.object(u,'run',return_value=json.dumps(local)),patch.object(u,'installed',side_effect=lambda name:desktop if name.endswith('desktop') else updater),patch.object(u,'check',side_effect=error,return_value=(remote,b'')):
        return u.system_check('testing','','https://example.org/releases.txt')
assert run(current,{'version':'1.3.0'})['candidate'] is None
assert run(current,{'version':'1.2.12-1'})['candidate'] is None
assert run(current,None)['candidate'] is None
assert run(current,{'version':'1.3.1'})['candidate']['kind']=='online'
assert run(current,None,desktop='1.2.12')['candidate']['kind']=='local'
assert run({'version':'1.3.0','status':{'phase':'prepared'}},None,desktop='1.2.12')['candidate']['kind']=='prepared'
failure=run(current,None,error=RuntimeError('Offline'))
assert failure['candidate'] is None and 'Could not check' in failure['message']
assert run(current,None,desktop='1.2.12',error=RuntimeError('Offline'))['candidate']['kind']=='local'
print('PASS: current/older/empty/error feeds expose no installation; newer/local/staged states do')
