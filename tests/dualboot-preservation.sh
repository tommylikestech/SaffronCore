#!/bin/bash
# Disposable 80 GiB QEMU fixture only, after the real alongside installation.
set -euo pipefail
grep -qw boot=live /proc/cmdline
test "$(cat /sys/class/dmi/id/sys_vendor)" = QEMU
test "$(blockdev --getsize64 /dev/vda)" = 85899345920
test "$(blkid -s TYPE -o value /dev/vda2)" = ext4
test "$(blkid -s TYPE -o value /dev/vda4)" = ext4
old=/mnt/saffroncore-dualboot-old
new=/mnt/saffroncore-dualboot-new
mkdir -p "$old" "$new"
mount -o ro,noload /dev/vda2 "$old"
trap 'umount -R /mnt/saffroncore-dualboot-new || true; umount /mnt/saffroncore-dualboot-old' EXIT
mount /dev/vda4 "$new"
mount /dev/vda1 "$new/boot/efi"
for name in dev proc sys; do
    mount --rbind "/$name" "$new/$name"
    mount --make-rslave "$new/$name"
done
python3 - <<'PY'
import hashlib, importlib.util, json, os, subprocess, sys, types
from pathlib import Path
old = Path('/mnt/saffroncore-dualboot-old')
root = Path('/mnt/saffroncore-dualboot-new')
esp = root/'boot/efi'
baseline = json.loads((old/'var/tmp/saffroncore-dualboot-before.json').read_text())
assert 'VERSION_ID="1.3.1"' in (old/'etc/os-release').read_text()
assert 'VERSION_ID="1.4.0"' in (root/'etc/os-release').read_text()
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def preserved():
    assert all(digest(old/name.lstrip('/')) == value for name, value in baseline['files'].items()), 'Old OS/user files changed'
    assert all(digest(esp/name) == value for name, value in baseline['efi'].items()), 'Existing EFI loader changed'
    table = json.loads(subprocess.check_output(['sfdisk', '--json', '/dev/vda'], text=True))['partitiontable']
    assert table['partitions'][:3] == baseline['partition_table']['partitiontable']['partitions']
preserved()
def variables():
    return {p.name: digest(p) for p in Path('/sys/firmware/efi/efivars').glob('Boot*-*')}
before = variables()
storage = {'rootMountPoint': str(root), 'firmwareType': 'efi'}
def call(command):
    return subprocess.run(['chroot', str(root), *command], env=dict(os.environ, DEBIAN_FRONTEND='noninteractive')).returncode
sys.modules['libcalamares'] = types.SimpleNamespace(
    globalstorage=types.SimpleNamespace(value=storage.get),
    utils=types.SimpleNamespace(target_env_call=call))
spec = importlib.util.spec_from_file_location('boot_job', '/usr/lib/calamares/modules/saffroncore-bootloader/main.py')
module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
result = module.run(); assert result is None, result
uuid = subprocess.check_output(['blkid', '-s', 'UUID', '-o', 'value', '/dev/vda4'], text=True).strip()
own = 'SaffronCore-' + uuid
assert (esp/'EFI'/own/'shimx64.efi').is_file()
assert f'GRUB_DISTRIBUTOR="{own}"' in (root/'etc/default/grub.d/zz-saffroncore-loader.cfg').read_text()
assert f'GRUB_DISTRIBUTOR="{own}"' in (root/'etc/default/grub').read_text()
preserved()
# Exercise Debian's real maintainer script: this used to select the first
# installation's directory when the second installation had no persistent ID.
scripts = list((root/'var/lib/dpkg/info').glob('shim-signed*.postinst'))
postinst = next(p for p in scripts if p.name in ('shim-signed.postinst', 'shim-signed:amd64.postinst'))
protected_before_maintenance = module.protected_efi_files(esp, own)
assert call(['/usr/bin/env', 'DPKG_MAINTSCRIPT_NAME=postinst',
             'DPKG_MAINTSCRIPT_PACKAGE=shim-signed', 'DPKG_MAINTSCRIPT_ARCH=amd64',
             '/bin/sh', '/' + str(postinst.relative_to(root)), 'configure',
             '1.51~1+deb13u1+16.1-2~deb13u1']) == 0
preserved()
assert module.protected_efi_files(esp, own) == protected_before_maintenance, 'A different EFI directory changed during shim maintenance'
assert variables() == before, 'Boot variables changed'
subprocess.run(['grub-script-check', str(root/'boot/grub/grub.cfg')], check=True)
report = {'old_os': '1.3.1', 'new_os': '1.4.0', 'new_loader': 'EFI/'+own+'/shimx64.efi',
          'old_files_and_account': 'unchanged', 'old_partitions': 'unchanged',
          'existing_efi_files': 'unchanged', 'boot_variables': 'unchanged',
          'protected_efi_files_during_maintenance': len(protected_before_maintenance),
          'actual_shim_maintainer_script': 'passed; retained the second installation loader identity'}
Path('/var/tmp/saffroncore-dualboot-after.json').write_text(json.dumps(report, indent=2)+'\n')
print('PASS: real alongside installation and Debian shim reconfiguration preserve the old OS, user data, partitions, existing EFI files and Boot variables')
PY
