#!/usr/bin/python3
"""Exercise real child-process lifecycle with the installed helper in disposable QEMU."""
from pathlib import Path
import json,os,pwd,subprocess,tempfile,time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
helper='/usr/lib/x86_64-linux-gnu/sddm/sddm-helper-start-wayland'
account=pwd.getpwnam('sddm');results=[]
for label,compositor,greeter,expected in (
 ('normal-greeter-exit','/usr/bin/weston --backend=headless --shell=kiosk --idle-time=0 --no-config','/usr/bin/true',0),
 ('greeter-failed-start','/usr/bin/weston --backend=headless --shell=kiosk --idle-time=0 --no-config','/nonexistent/saffroncore-greeter',2),
 ('greeter-error-exit','/usr/bin/weston --backend=headless --shell=kiosk --idle-time=0 --no-config','/usr/bin/false',2),
 ('compositor-clean-exit','/usr/bin/true','/usr/bin/true',2),
 ('compositor-failed-start','/nonexistent/saffroncore-compositor','/usr/bin/true',2)):
 with tempfile.TemporaryDirectory(prefix='saffroncore-helper-test-') as directory:
  os.chown(directory,account.pw_uid,account.pw_gid);os.chmod(directory,0o700)
  started=time.monotonic()
  result=subprocess.run(['runuser','-u','sddm','--','env','XDG_RUNTIME_DIR='+directory,'XDG_CACHE_HOME='+directory,helper,compositor,greeter],capture_output=True,text=True,timeout=15)
  elapsed=time.monotonic()-started
  assert result.returncode==expected,(label,result.returncode,result.stdout,result.stderr)
  assert elapsed<12
  if expected==2 and label!='compositor-failed-start':assert elapsed>=1.8,elapsed
  results.append({'path':label,'exit_code':result.returncode,'seconds':round(elapsed,3)})
print(json.dumps(results,indent=2))
with tempfile.TemporaryDirectory(prefix='saffroncore-helper-budget-') as directory:
 os.chown(directory,account.pw_uid,account.pw_gid);os.chmod(directory,0o700)
 args=['runuser','-u','sddm','--','env','XDG_RUNTIME_DIR='+directory,'XDG_CACHE_HOME='+directory,
       helper,'/nonexistent/saffroncore-compositor','/usr/bin/true']
 codes=[]
 for _ in range(3):
  result=subprocess.run(args,capture_output=True,text=True,timeout=15);codes.append(result.returncode)
 args[-2]='/usr/bin/touch '+directory+'/unexpected-child'
 result=subprocess.run(args,capture_output=True,text=True,timeout=15);codes.append(result.returncode)
 assert codes==[2,2,2,0],codes
 assert not (Path(directory)/'unexpected-child').exists()
 budget=Path(directory)/'saffroncore-greeter-failures'
 assert len(budget.read_text().splitlines())==4
 # Unsafe state fails closed; do not follow a symlink or create child processes.
 budget.unlink();budget.symlink_to('/etc/passwd')
 result=subprocess.run(args,capture_output=True,text=True,timeout=15)
 assert result.returncode==0 and not (Path(directory)/'unexpected-child').exists()
 print('PASS: three failures stop retries; unsafe state is rejected without launching children')
