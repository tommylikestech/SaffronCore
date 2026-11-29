"""Install to the selected disk without writing UEFI Boot* variables."""
from pathlib import Path
import hashlib
import json
import shutil
import libcalamares


def boot_variables():
    directory = Path('/sys/firmware/efi/efivars')
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.glob('Boot*-*')}


def run():
    root = Path(libcalamares.globalstorage.value('rootMountPoint') or '/')
    if root == Path('/') or not root.is_mount():
        return ('Invalid target', 'The installation target must be a separate mounted filesystem.')
    def call(args):
        if libcalamares.utils.target_env_call(args) != 0:
            raise RuntimeError('Command failed: ' + ' '.join(args))
    try:
        if libcalamares.globalstorage.value('firmwareType') == 'efi':
            esp = root / 'boot/efi'
            if not esp.is_mount():
                raise RuntimeError('The selected EFI System Partition is not mounted at /boot/efi.')
            before = boot_variables()
            evidence = root / 'var/lib/saffroncore/boot-install'
            evidence.mkdir(parents=True, exist_ok=True)
            (evidence / 'efi-before.json').write_text(json.dumps(before, indent=2))
            own = esp / 'EFI/SaffronCore'
            if own.exists():
                shutil.copytree(own, evidence / 'previous-saffroncore-loader', dirs_exist_ok=True)
            # Also tell later Debian GRUB package upgrades to leave NVRAM alone.
            call(['sh', '-c', "printf '%s\\n' 'grub-efi-amd64 grub2/update_nvram boolean false' 'grub-efi-amd64 grub2/force_efi_extra_removable boolean false' | debconf-set-selections"])
            call(['grub-install', '--target=x86_64-efi', '--efi-directory=/boot/efi',
                  '--bootloader-id=SaffronCore', '--no-nvram', '--uefi-secure-boot'])
            for name in ('shimx64.efi', 'grubx64.efi'):
                if not (own / name).is_file():
                    raise RuntimeError('Signed EFI loader was not installed: ' + name)
            fallback = esp / 'EFI/BOOT'
            # FAT is case-insensitive. Never replace a pre-existing fallback.
            if not fallback.exists() or not any(fallback.iterdir()):
                fallback.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(own / 'shimx64.efi', fallback / 'BOOTX64.EFI')
                for name in ('grubx64.efi', 'mmx64.efi', 'grub.cfg'):
                    if (own / name).exists():
                        shutil.copyfile(own / name, fallback / name)
                note = 'New, empty fallback path populated with the signed shim chain.'
            else:
                note = 'Existing EFI/BOOT preserved. Select EFI/SaffronCore/shimx64.efi using your existing boot manager if needed.'
            # Do not install shim's automatic boot-entry registration helper.
            after = boot_variables()
            (evidence / 'efi-after.json').write_text(json.dumps(after, indent=2))
            (evidence / 'README.txt').write_text(note + '\nBootOrder and BootNext were not changed by SaffronCore.\n')
            if before != after:
                raise RuntimeError('EFI boot variables changed unexpectedly. Installation stopped; evidence is saved on the target.')
        else:
            loader = libcalamares.globalstorage.value('bootLoader') or {}
            path = loader.get('installPath')
            if not path or not path.startswith('/dev/'):
                raise RuntimeError('No BIOS boot disk was selected.')
            call(['grub-install', '--target=i386-pc', '--recheck', path])
        call(['grub-mkconfig', '-o', '/boot/grub/grub.cfg'])
    except Exception as error:
        return ('Bootloader installation stopped', str(error))
    return None
