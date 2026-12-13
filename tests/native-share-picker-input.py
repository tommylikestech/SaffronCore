#!/usr/bin/python3
"""Exercise the installed chooser's real stdin rejection and timeout contract."""
from pathlib import Path
import os,subprocess,time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
environment=os.environ.copy();environment['XDG_SESSION_DESKTOP']='saffroncore-native'
command=['/usr/bin/saffroncore-native-share-picker']
for label,data in (
 ('empty',b''),('oversized',b'A'*16385),('too-many',b'DP-1\n'*33),
 ('blank-row',b'DP-1\n\n'),('control-character',b'DP-1\x00\n'),
 ('whitespace-name',b'DP 1\n'),('long-name',b'A'*129+b'\n'),('invalid-utf8',b'\xff\n')):
 result=subprocess.run(command,input=data,env=environment,capture_output=True,timeout=5)
 assert result.returncode==1 and result.stdout==b'',(label,result.returncode,result.stdout)
 print('PASS:',label,'declined without output')
process=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=environment)
started=time.monotonic()
try:
 assert process.wait(timeout=5)==1
 elapsed=time.monotonic()-started
 assert 1.8<=elapsed<5,elapsed
 assert process.stdout.read()==b''
 print('PASS: incomplete stdin timed out after',round(elapsed,3),'seconds without output')
finally:
 process.stdin.close();process.stdout.close();process.stderr.close()
