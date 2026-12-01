#!/usr/bin/env python3
"""Validate existing-OS menu trust boundaries without writing a bootloader."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest

sys.modules['libcalamares'] = types.SimpleNamespace()
root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('boot', root / 'packages/saffroncore-desktop/root/usr/lib/calamares/modules/saffroncore-bootloader/main.py')
boot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(boot)

class ExistingOS(unittest.TestCase):
    def test_chain_menu_does_not_interpret_untrusted_names(self):
        with tempfile.TemporaryDirectory() as folder:
            esp = Path(folder)
            for name in ('SaffronCore/shimx64.efi', 'BOOT/BOOTX64.EFI', 'Microsoft/Boot/bootmgfw.efi', 'debian/shimx64.efi', "bad';reboot;'/grubx64.efi", 'line\nbreak/grubx64.efi'):
                path = esp / 'EFI' / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'loader fixture')
            menu = boot.other_efi_menu(esp, '12AB-34CD', 'SaffronCore')
            self.assertEqual(menu.count('menuentry '), 2)
            self.assertIn('/EFI/Microsoft/Boot/bootmgfw.efi', menu)
            self.assertIn('/EFI/debian/shimx64.efi', menu)
            self.assertNotIn('reboot', menu)
            self.assertNotIn('line\nbreak', menu)
            grub = '\n'.join(menu.splitlines()[2:])
            subprocess.run(['grub-script-check'], input=grub, text=True, check=True)
            with self.assertRaises(ValueError):
                boot.other_efi_menu(esp, '1234;reboot', 'SaffronCore')

    def test_preservation_evidence_covers_existing_fallback_and_other_os(self):
        with tempfile.TemporaryDirectory() as folder:
            esp = Path(folder)
            for name in ('BOOT/BOOTX64.EFI', 'Microsoft/Boot/bootmgfw.efi', 'SaffronCore/shimx64.efi'):
                path = esp / 'EFI' / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'original')
            before = boot.protected_efi_files(esp, 'SaffronCore')
            (esp / 'EFI/SaffronCore/shimx64.efi').write_bytes(b'updated own loader')
            self.assertEqual(before, boot.protected_efi_files(esp, 'SaffronCore'))
            (esp / 'EFI/BOOT/BOOTX64.EFI').write_bytes(b'unexpected change')
            self.assertNotEqual(before, boot.protected_efi_files(esp, 'SaffronCore'))
            self.assertIn('EFI/Microsoft/Boot/bootmgfw.efi', before)

unittest.main()
