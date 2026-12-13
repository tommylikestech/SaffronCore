#!/usr/bin/python3
"""Observe the real installed SDDM greeter for 20 seconds; no comparison claim."""
from pathlib import Path
import json,os,pwd,time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU' and os.getuid()==0
uid=pwd.getpwnam('sddm').pw_uid;clock_ticks=os.sysconf('SC_CLK_TCK')
def sample():
 values={}
 for p in Path('/proc').iterdir():
  if not p.name.isdecimal():continue
  try:
   if p.stat().st_uid!=uid and '/system.slice/sddm.service' not in (p/'cgroup').read_text():continue
   stat=(p/'stat').read_text().rsplit(')',1)[1].split()
   fields=dict(line.split(':',1) for line in (p/'smaps_rollup').read_text().splitlines()[1:])
   values[p.name]={'name':(p/'comm').read_text().strip(),'ticks':int(stat[11])+int(stat[12]),'pss_kib':int(fields['Pss'].split()[0])}
  except (OSError,ValueError):continue
 return values
before=sample();assert any(v['name'].startswith('sddm-greeter') for v in before.values()),before
start=time.monotonic();time.sleep(20);elapsed=time.monotonic()-start;after=sample()
assert set(before)==set(after),'Greeter process population changed during sample'
cpu=sum(after[k]['ticks']-before[k]['ticks'] for k in after)/clock_ticks/elapsed*100
print(json.dumps({'seconds':round(elapsed,3),'greeter_and_manager_pss_mib':round(sum(v['pss_kib'] for v in after.values())/1024,3),
 'cpu_percent_one_core':round(cpu,3),'processes':after,
 'limits':'One 20-second software-rendered QEMU observation including SDDM UID and manager cgroup; not a matched GDM, hardware, battery or whole-desktop comparison.'},indent=2))
