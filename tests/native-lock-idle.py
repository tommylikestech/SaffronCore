#!/usr/bin/python3
"""Read installed locker cgroup usage for 20 seconds; no improvement claim."""
import json,os,subprocess,time
from pathlib import Path
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU' and os.getuid()!=0
group=subprocess.check_output(['systemctl','--user','show','saffroncore-native-lockscreen.service',
 '-p','ControlGroup','--value'],text=True).strip()
assert group.startswith('/user.slice/') and group.endswith('/saffroncore-native-lockscreen.service')
folder=Path('/sys/fs/cgroup')/group.lstrip('/')
def cpu():return int(dict(line.split() for line in (folder/'cpu.stat').read_text().splitlines())['usage_usec'])
def memory():
 result=[]
 for item in (folder/'cgroup.procs').read_text().split():
  proc=Path('/proc')/item
  try:
   fields=dict(line.split(':',1) for line in (proc/'smaps_rollup').read_text().splitlines()[1:])
   result.append({'pid':int(item),'pss_kib':int(fields['Pss'].split()[0]),'name':(proc/'comm').read_text().strip()})
  except OSError:pass
 return result
before=cpu();start=time.monotonic();time.sleep(20);elapsed=time.monotonic()-start
processes=memory()
print(json.dumps({'seconds':round(elapsed,3),'locker_cgroup_cpu_percent_one_core':round((cpu()-before)/elapsed/10000,4),
 'locker_pss_mib':round(sum(p['pss_kib'] for p in processes)/1024,3),'processes':processes,
 'limits':'20-second QEMU software-rendering observation of locker only; not whole-desktop, battery or matched GNOME benchmark.'},indent=2))
