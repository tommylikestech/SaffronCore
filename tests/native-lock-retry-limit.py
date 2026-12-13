#!/usr/bin/python3
"""Real bounded locker crash recovery; QA VM only, leaves PAM lock active."""
import json,os,signal,subprocess,sys,time
from pathlib import Path
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU' and os.getuid()!=0
sys.path.insert(0,'/usr/share/saffroncore/native')
from ipc import request
unit='saffroncore-native-lockscreen.service'
def control(*args):return subprocess.check_output(['systemctl','--user',*args],text=True).strip()
def state():return dict(line.split('=',1) for line in control('show',unit,'-p','MainPID','-p','ActiveState','-p','Result').splitlines())
subprocess.run(['saffroncore-native-lock'],check=True,timeout=20)
control('reset-failed',unit)
crashes=0
while crashes<5:
 previous=state();assert previous['ActiveState']=='active',previous
 os.kill(int(previous['MainPID']),signal.SIGKILL);crashes+=1
 deadline=time.monotonic()+5
 while time.monotonic()<deadline:
  assert request('saffroncore/session-state')['locked']
  current=state()
  if current['ActiveState']=='active' and current['MainPID']!=previous['MainPID']:break
  time.sleep(.05)
 if current['ActiveState']=='failed':break
# systemd 257 retains Result=signal when a restart is rate-limited. Verify the
# stable failed state and actual journal reason, not an assumed Result string.
assert 3<=crashes<=4 and current['ActiveState']=='failed' and current['MainPID']=='0',current
log=subprocess.check_output(['journalctl','--user','-u',unit,'--no-pager','-n','15','-o','cat'],text=True)
assert 'Start request repeated too quickly.' in log,log
fallback='saffroncore-native-lockscreen-fallback.service'
deadline=time.monotonic()+6
while time.monotonic()<deadline:
 assert request('saffroncore/session-state')['locked']
 if control('show',fallback,'-p','ActiveState','--value')=='active':break
 time.sleep(.1)
assert control('show',fallback,'-p','ActiveState','--value')=='active'
pid=control('show',fallback,'-p','MainPID','--value')
subprocess.run(['saffroncore-native-lock'],check=True,timeout=5)
assert control('show',fallback,'-p','MainPID','--value')==pid
print(json.dumps({'result':'PASS','crashes_before_bounded_stop':crashes,
 'desktop_remained_locked':True,'recovery_password_screen_started':True,
 'duplicate_request_kept_recovery_client':True},indent=2))
