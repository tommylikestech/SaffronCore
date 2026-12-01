"""Install to the selected disk without writing UEFI Boot* variables."""
from pathlib import Path
import hashlib
import json
import shutil
import re
import stat
import subprocess
import libcalamares


def boot_variables():
    directory = Path('/sys/firmware/efi/efivars')
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.glob('Boot*-*')}


def filesystem_uuid(path):
    value = subprocess.check_output(['findmnt', '-n', '-o', 'UUID', '--target', str(path)], text=True).strip()
    if not re.fullmatch('[A-Fa-f0-9-]{4,64}', value):
        raise RuntimeError('The selected filesystem has no usable UUID.')
    return value


def other_efi_menu(esp, uuid, own_name):
    """Chain existing loaders directly; never mount or execute another OS."""
    if not re.fullmatch('[A-Fa-f0-9-]{4,64}', uuid):
        raise ValueError('Invalid EFI filesystem UUID')
    result = '#!/bin/sh\nexec tail -n +3 "$0"\n'
    for folder in sorted((esp / 'EFI').iterdir()):
        if not folder.is_dir() or folder.name.lower() in ('boot', own_name.lower()):
            continue
        if not re.fullmatch('[A-Za-z0-9_.-]{1,80}', folder.name):
            continue
        candidates = ['Boot/bootmgfw.efi'] if folder.name.lower() == 'microsoft' else ['shimx64.efi', 'grubx64.efi']
        loader = next((name for name in candidates if (folder / name).is_file()), None)
        if loader:
            title = 'Windows Boot Manager' if folder.name.lower() == 'microsoft' else 'Existing OS (' + folder.name + ')'
            result += f"menuentry '{title}' {{\n    search --no-floppy --fs-uuid --set=root {uuid}\n    chainloader /EFI/{folder.name}/{loader}\n}}\n"
    return result


def protected_efi_files(esp, own_name, allow_fallback=False):
    result = {}
    for path in esp.rglob('*'):
        relative = path.relative_to(esp)
        parts = [part.lower() for part in relative.parts]
        if parts[:2] == ['efi', own_name.lower()] or allow_fallback and parts[:2] == ['efi', 'boot']:
            continue
        if path.is_file():
            result[str(relative)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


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
            filesystem = subprocess.check_output(['findmnt', '-n', '-o', 'FSTYPE', '--target', str(esp)], text=True).strip()
            if filesystem != 'vfat':
                raise RuntimeError('Select a FAT32 EFI System Partition and mount it at /boot/efi without formatting an existing shared partition.')
            if shutil.disk_usage(esp).free < 16 * 1024 * 1024:
                raise RuntimeError('At least 16 MiB of free space is needed on the selected EFI System Partition. Existing boot files were not changed.')
            root_uuid = filesystem_uuid(root)
            own_name = 'SaffronCore'
            previous = esp / 'EFI' / own_name / 'grub.cfg'
            if (esp / 'EFI' / own_name).exists() and (not previous.is_file() or root_uuid not in previous.read_text(errors='replace')):
                own_name += '-' + root_uuid
                candidate = esp / 'EFI' / own_name
                if candidate.exists() and (not (candidate / 'grub.cfg').is_file() or root_uuid not in (candidate / 'grub.cfg').read_text(errors='replace')):
                    raise RuntimeError('The target EFI loader directory already belongs to another installation. Existing files were not changed.')
            before = boot_variables()
            evidence = root / 'var/lib/saffroncore/boot-install'
            evidence.mkdir(parents=True, exist_ok=True)
            (evidence / 'efi-before.json').write_text(json.dumps(before, indent=2))
            own = esp / 'EFI' / own_name
            if own.exists():
                shutil.copytree(own, evidence / 'previous-saffroncore-loader', dirs_exist_ok=True)
            # Debian shim updates derive the target loader from GRUB_DISTRIBUTOR.
            # Keep the same directory when a later package update invokes
            # grub-install without an explicit bootloader ID.
            identity = root / 'etc/default/grub.d/zz-saffroncore-loader.cfg'
            identity.parent.mkdir(parents=True, exist_ok=True)
            identity.write_text('# This installation owns this EFI loader directory.\n'
                                f'GRUB_DISTRIBUTOR="{own_name}"\n')
            # Keep the base configuration and fragments on the same ID. GRUB
            # readers can load fragments in different orders; the packaged
            # branding default must not override this ID. Preserve cryptodisk
            # and other installer-generated settings.
            defaults = root / 'etc/default/grub'
            content = defaults.read_text() if defaults.exists() else ''
            setting = f'GRUB_DISTRIBUTOR="{own_name}"'
            if re.search(r'^GRUB_DISTRIBUTOR=.*$', content, re.M):
                content = re.sub(r'^GRUB_DISTRIBUTOR=.*$', setting, content, flags=re.M)
            else:
                content = content.rstrip('\n') + '\n' + setting + '\n'
            defaults.write_text(content)
            # Also tell later Debian GRUB package upgrades to leave NVRAM alone.
            call(['sh', '-c', "printf '%s\\n' 'grub-efi-amd64 grub2/update_nvram boolean false' 'grub-efi-amd64 grub2/force_efi_extra_removable boolean false' | debconf-set-selections"])
            fallback = esp / 'EFI/BOOT'
            populate_fallback = not fallback.exists() or not any(fallback.iterdir())
            protected_before = protected_efi_files(esp, own_name, populate_fallback)
            (evidence / 'files-before.json').write_text(json.dumps(protected_before, indent=2))
            call(['grub-install', '--target=x86_64-efi', '--efi-directory=/boot/efi',
                  '--bootloader-id=' + own_name, '--no-nvram', '--uefi-secure-boot'])
            for name in ('shimx64.efi', 'grubx64.efi'):
                if not (own / name).is_file():
                    raise RuntimeError('Signed EFI loader was not installed: ' + name)
            # FAT is case-insensitive. Never replace a pre-existing fallback.
            if populate_fallback:
                fallback.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(own / 'shimx64.efi', fallback / 'BOOTX64.EFI')
                for name in ('grubx64.efi', 'mmx64.efi', 'grub.cfg'):
                    if (own / name).exists():
                        shutil.copyfile(own / name, fallback / name)
                note = 'New, empty fallback path populated with the signed shim chain.'
            else:
                note = f'Existing EFI/BOOT preserved. Select EFI/{own_name}/shimx64.efi using your existing boot manager if needed.'
            menu = root / 'etc/grub.d/41_saffroncore_other_efi'
            menu.write_text(other_efi_menu(esp, filesystem_uuid(esp), own_name))
            menu.chmod(0o755)
            # Do not install shim's automatic boot-entry registration helper.
            after = boot_variables()
            protected_after = protected_efi_files(esp, own_name, populate_fallback)
            (evidence / 'files-after.json').write_text(json.dumps(protected_after, indent=2))
            (evidence / 'efi-after.json').write_text(json.dumps(after, indent=2))
            (evidence / 'README.txt').write_text(note + '\nBootOrder and BootNext were not changed by SaffronCore.\n')
            if before != after:
                raise RuntimeError('EFI boot variables changed unexpectedly. Installation stopped; evidence is saved on the target.')
            if protected_before != protected_after:
                raise RuntimeError('Existing EFI files changed unexpectedly. Installation stopped; evidence is saved on the target.')
        else:
            loader = libcalamares.globalstorage.value('bootLoader') or {}
            path = loader.get('installPath')
            if not path or not path.startswith('/dev/') or not stat.S_ISBLK(Path(path).stat().st_mode):
                raise RuntimeError('No BIOS boot disk was selected.')
            # BIOS has no separate EFI files to chain. Discover other installed
            # systems during this explicit installation using Debian os-prober.
            (root / 'etc/default/grub.d/saffroncore-dualboot.cfg').write_text('GRUB_DISABLE_OS_PROBER=false\n')
            call(['grub-install', '--target=i386-pc', '--recheck', path])
        call(['grub-mkconfig', '-o', '/boot/grub/grub.cfg'])
    except Exception as error:
        return ('Bootloader installation stopped', str(error))
    return None
