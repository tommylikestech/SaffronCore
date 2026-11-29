#!/usr/bin/python3
"""Migrate package-owned branding, without changing any EFI file or boot entry."""
import json
from pathlib import Path
import shutil

base = Path('/var/backups/saffroncore/rename')
record = base / 'modified.json'
if record.exists() and not (base / 'restored').exists():
    for original in json.loads(record.read_text()):
        # Only rename old vendor conffiles, leaving shared system conffiles to dpkg.
        if not original.startswith('/etc/') or 'saffron' not in original or 'saffroncore' in original:
            continue
        target = Path(original.replace('saffron', 'saffroncore'))
        backup = base / original.lstrip('/')
        if backup.is_file() and target.is_file() and not target.is_symlink():
            data = backup.read_bytes()
            try:
                data = data.decode().replace('Saffron', 'SaffronCore').replace('Safron', 'SaffronCore').replace('saffron', 'saffroncore').replace('SAFFRON', 'SAFFRONCORE').encode()
            except UnicodeError:
                pass
            target.write_bytes(data)
    (base / 'restored').touch()

for filename in ('/etc/dconf/profile/user', '/etc/gdm3/greeter.dconf-defaults', '/etc/calamares/settings.conf', '/etc/issue', '/etc/issue.net'):
    path = Path(filename)
    if path.is_file():
        text = path.read_text()
        # Idempotent replacement; never rename accounts or machine hostnames.
        import re
        text = re.sub(r'Saffron(?!Core)', 'SaffronCore', text)
        text = re.sub(r'saffron(?!core)', 'saffroncore', text)
        path.write_text(text)

# Remove only obsolete generated dconf output; dpkg owns the old source files.
old_db = Path('/etc/dconf/db/saffron')
if old_db.is_file():
    old_db.unlink()
