#!/bin/bash
# Read-only evidence from a disposable guest. Compare snapshots across updates.
set -euo pipefail
python3 - "$@" <<'PY'
import hashlib, json, sys
from pathlib import Path
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
state = {'grub_menu': digest(Path('/boot/grub/grub.cfg')) if Path('/boot/grub/grub.cfg').exists() else None,
         'efi_files': {str(p.relative_to('/boot/efi')): digest(p) for p in Path('/boot/efi').rglob('*') if p.is_file()},
         'boot_variables': {p.name: digest(p) for p in Path('/sys/firmware/efi/efivars').glob('Boot*-*') if not p.name.startswith('BootCurrent-')}}
target = Path('/var/tmp/saffroncore-boot-baseline.json')
if sys.argv[1] == 'save': target.write_text(json.dumps(state,indent=2)); print('Saved GRUB menu, EFI file and persistent Boot-variable hashes')
else:
 assert json.loads(target.read_text()) == state, 'EFI files or persistent Boot variables changed'
 print('PASS: GRUB menu, all EFI file hashes and persistent Boot-variable hashes unchanged')
PY
