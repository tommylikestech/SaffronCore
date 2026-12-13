#!/usr/bin/python3
"""Read-only firmware/ESP snapshot around native package installation in QA."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
assert Path('/sys/firmware/efi').exists()
assert 'SecureBoot enabled' in subprocess.check_output(['mokutil','--sb-state'],text=True)
def hashes(root, pattern='**/*'):
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.glob(pattern)) if p.is_file()}
data = {'efi_files':hashes(Path('/boot/efi')), 'boot_variables':hashes(Path('/sys/firmware/efi/efivars'),'Boot*'),
        'secure_boot':subprocess.check_output(['mokutil','--sb-state'],text=True).strip(),
        'kernel_lockdown':Path('/sys/kernel/security/lockdown').read_text().strip()}
target=Path(sys.argv[2])
if sys.argv[1] == 'record':
    target.write_text(json.dumps(data,indent=2)+'\n')
elif sys.argv[1] == 'check':
    assert json.loads(target.read_text()) == data, 'EFI/boot/security state changed'
    print('PASS: Secure Boot enabled; every EFI file and Boot variable preserved; kernel lockdown unchanged')
else:
    raise ValueError('record or check required')
print(json.dumps(data,indent=2))
