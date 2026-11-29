#!/bin/bash
# ONLY in a disposable UEFI VM booted from the live ISO after installation.
# /dev/vda must be that VM's test disk. Never run on a physical laptop.
set -euo pipefail
grep -qw boot=live /proc/cmdline
test -d /sys/firmware/efi
test "$(cat /sys/class/dmi/id/sys_vendor)" = 'QEMU'
rootdev=$(lsblk -nrpo NAME,FSTYPE /dev/vda | awk '$2=="ext4" {print $1}')
espdev=$(lsblk -nrpo NAME,FSTYPE /dev/vda | awk '$2=="vfat" {print $1}')
[[ $rootdev =~ ^/dev/vda[0-9]+$ && $espdev =~ ^/dev/vda[0-9]+$ ]]
target=/mnt/saffroncore-efi-test
mkdir -p "$target"
mount "$rootdev" "$target"
trap 'umount -R /mnt/saffroncore-efi-test' EXIT
mount "$espdev" "$target/boot/efi"
for name in dev proc sys; do mount --rbind "/$name" "$target/$name"; mount --make-rslave "$target/$name"; done
python3 - <<'PY'
import hashlib, importlib.util, json, subprocess, sys, types
from pathlib import Path
root=Path('/mnt/saffroncore-efi-test'); esp=root/'boot/efi'
fallback=esp/'EFI/BOOT'
assert (fallback/'BOOTX64.EFI').is_file(), 'No signed fallback from the first installation'
(fallback/'existing-owner.txt').write_text('Preserve this existing fallback directory.\n')
other=esp/'EFI/OtherOS'; other.mkdir(exist_ok=True)
(other/'owner.txt').write_text('Preserve unrelated operating systems.\n')
def digest(folder):
 return {str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.rglob('*') if p.is_file()}
before=digest(fallback); unrelated=digest(other)
storage={'rootMountPoint':str(root),'firmwareType':'efi'}
def call(args):
 print('Target command:',args,flush=True)
 return subprocess.run(['chroot',str(root),*args]).returncode
sys.modules['libcalamares']=types.SimpleNamespace(globalstorage=types.SimpleNamespace(value=storage.get),utils=types.SimpleNamespace(target_env_call=call))
spec=importlib.util.spec_from_file_location('boot_job','/usr/lib/calamares/modules/saffroncore-bootloader/main.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
result=module.run(); assert result is None,result
assert before==digest(fallback),'Existing fallback changed'
assert unrelated==digest(other),'Unrelated EFI files changed'
evidence=root/'var/lib/saffroncore/boot-install'
assert json.loads((evidence/'efi-before.json').read_text())==json.loads((evidence/'efi-after.json').read_text())
print('PASS: actual signed GRUB installation preserved existing fallback, unrelated EFI files and every Boot variable')
PY
