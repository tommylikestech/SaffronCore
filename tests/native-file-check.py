#!/usr/bin/python3
"""Run in the disposable Beta 4 VM with ClamAV definitions and the official
68-byte EICAR antivirus test file as the single argument. Never execute it."""
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import zipfile

assert os.geteuid() and Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
sys.path.insert(0, '/usr/share/saffroncore')
import file_protection as files

fixture = Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(fixture).hexdigest() == '275a021bbfb6489e54d471899f7db9d1663fc695ec2fe2a2c4538aabf651fd0f'
assert files.definitions_ready()
assert files.MAX_SIZE == 1024**3

with tempfile.TemporaryDirectory(dir=Path.home()) as work:
    target = Path(work)
    files.HOLD = target/'hold'
    files.private(files.HOLD)
    def capture(path):
        key = files.hold(path, path.lstat())
        assert not path.exists()
        return key

    text = target/'test.txt'
    text.write_bytes(fixture)
    archive = target/'test.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('sample.txt',fixture)
    clean = target/'clean.txt'
    clean.write_text('clean')
    keys = [capture(x) for x in (text, archive, clean)]
    assert files.check_batch(keys, target)==['flagged','flagged','clear']
    assert clean.read_text()=='clean' and not text.exists() and not archive.exists()
    for key in keys[:2]:
        token = files.read(key)['token']
        try:
            files.retry(key, token)
        except ValueError:
            pass
        else:
            raise AssertionError('flagged file requeued')
        files.decision(key, token, 'delete')
        assert not files.item_path(key).exists()
    print('PASS real local engine flagged the test file and ZIP, released the control, deleted only reviewed items', flush=True)

    def sized(size):
        with clean.open('wb') as stream:
            stream.write(b'local scanner test\0')
            stream.truncate(size)
        return capture(clean)

    key = sized(files.MAX_SIZE+1)
    assert files.check_batch([key], target)==['large']
    assert not clean.exists()
    key = sized(114*files.MIB)
    record = files.read(key)
    files.finish(key,record,'large',target)
    old = files.read(key)['token']
    files.retry(key,old)
    assert files.read(key)['state']=='waiting' and files.read(key)['token']!=old
    assert files.check_batch([key],target)==['clear'] and clean.stat().st_size==114*files.MIB
    key = sized(files.MAX_SIZE)
    assert files.check_batch([key],target)==['clear'] and clean.stat().st_size==files.MAX_SIZE
    print('PASS rescan above previous cap, one GiB and one byte over')
