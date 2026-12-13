#!/usr/bin/python3
"""Exercise real compositor display changes in one disposable QEMU case at a time."""
from pathlib import Path
import copy,json,os,select,subprocess,sys,tempfile,time
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert os.getuid()!=0
sys.path.insert(0,'/usr/share/saffroncore/native')
import displays

def first(process):
    assert select.select([process.stdout],[],[],15)[0], 'Preview guardian did not respond'
    line=process.stdout.readline()
    assert line,line
    return json.loads(line)

def finish(process, response=b'revert\n', timeout=15):
    if response is not None:
        process.stdin.write(response)
    process.wait(timeout=timeout)
    values=[json.loads(line) for line in process.stdout.read().splitlines()]
    process.stdin.close();process.stdout.close()
    return values

before=displays.snapshot()
assert len(before)==1 and before[0]['name']=='Virtual-1', 'This QA case expects the known single-monitor VM'
desired=displays.layout(before);desired[0]['scale']=1.25 if before[0]['scale']==1 else 1.0
case=sys.argv[1]
if case=='mode':
    desired[0]['scale']=1.0
    desired[0]['mode']=next(value for value in before[0]['modes'] if value['width']==1024 and value['height']==768)
elif case=='rotate':
    desired[0]['scale']=1.0;desired[0]['transform']='90'
processes=[]
with tempfile.TemporaryDirectory(prefix='saffroncore-display-qa-') as directory:
    env={**os.environ,'XDG_CONFIG_HOME':directory}
    saved=Path(directory)/'saffroncore/native-displays.json'
    def start(wanted=desired, baseline=None):
        process=subprocess.Popen([sys.executable,'/usr/share/saffroncore/native/display_transaction.py'],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0,env=env)
        processes.append(process)
        process.stdin.write(json.dumps({'baseline':baseline or displays.digest(before),'outputs':wanted}).encode()+b'\n')
        return process
    try:
        if case in ('stale','last-off','invalid-mode'):
            wanted=copy.deepcopy(desired)
            if case=='last-off':wanted[0]['enabled']=False
            if case=='invalid-mode':wanted[0]['mode']={'width':1234,'height':567,'refresh':60000}
            process=start(wanted, '0'*64 if case=='stale' else None)
            result=first(process);assert result['phase']=='error',result
            process.wait(timeout=5);assert process.returncode
            assert displays.matches(displays.snapshot(),displays.layout(before)) and not saved.exists()
        elif case=='concurrent':
            process=start();assert first(process)['phase']=='preview'
            other=start();result=first(other);assert result['phase']=='error' and 'already open' in result['message'],result
            other.wait(timeout=5)
            assert displays.matches(displays.snapshot(),desired)
            result=finish(process);assert any(row['phase']=='reverted' for row in result),result
        else:
            if case=='save-error':
                saved.parent.mkdir();saved.write_text('{"version":99,"retain":"fixture"}')
                original=saved.read_bytes()
            process=start();result=first(process)
            assert result['phase']=='preview',result
            assert displays.matches(displays.snapshot(),desired)
            if case=='keep':
                result=finish(process,b'keep\n')
                assert result==[{'phase':'kept'}],result
                assert saved.stat().st_mode & 0o777==0o600
                data=json.loads(saved.read_text())
                assert data['outputs']==desired and data['identity']==displays.identity(before)
                displays.apply(displays.layout(before))
                original_config=displays.CONFIG
                try:
                    displays.CONFIG=saved
                    assert displays.restore_saved()
                    assert displays.matches(displays.snapshot(),desired)
                finally:displays.CONFIG=original_config
            elif case=='timeout':
                start_time=time.monotonic()
                result=finish(process,None,30)
                assert time.monotonic()-start_time>=19
                assert result==[{'phase':'reverted','reason':'timeout'}],result
            elif case=='disconnect':
                process.stdin.close()
                process.wait(timeout=10)
                result=[json.loads(line) for line in process.stdout.read().splitlines()]
                assert any(row['phase']=='reverted' for row in result),result
            elif case=='terminate':
                process.terminate();process.wait(timeout=15)
                result=[json.loads(line) for line in process.stdout.read().splitlines()]
                assert any(row['phase']=='reverted' and row['reason']=='interrupted' for row in result),result
            elif case=='save-error':
                result=finish(process,b'keep\n')
                assert any(row['phase']=='error' for row in result),result
                assert saved.read_bytes()==original
            elif case in ('revert','mode','rotate'):
                result=finish(process)
                assert result==[{'phase':'reverted','reason':'cancelled'}],result
            else:raise AssertionError(case)
            if case!='keep':
                assert displays.matches(displays.snapshot(),displays.layout(before))
                assert not saved.exists() or case=='save-error'
        print('PASS: real compositor display transaction '+case,flush=True)
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
                try:process.wait(timeout=15)
                except subprocess.TimeoutExpired:process.kill();process.wait()
            for stream in (process.stdin,process.stdout,process.stderr):
                if stream and not stream.closed:stream.close()
        displays.rollback(before)
        assert displays.matches(displays.snapshot(),displays.layout(before))
