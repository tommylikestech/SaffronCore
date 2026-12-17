#!/usr/bin/python3
"""Validate the opt-in app transition and the frozen 2.2 Stable catalog."""
from pathlib import Path
import hashlib
import runpy
import sys

repo = Path(__file__).resolve().parents[1]
app = runpy.run_path(str(repo / 'scripts/native-apps.py'))
protected, old = app['PROTECTED'], app['LEGACY']
assert set(old).isdisjoint(protected | set(app['REPLACEMENTS']))
check = app['check_plan']
check('Remv nautilus [1]\nRemv gnome-console:amd64 [1]', ['nautilus', 'gnome-console'])
for change, expected in [
    ('Remv nautilus\nRemv personal-package', ['nautilus']),
    ('Remv unknown', ['unknown']),
    ('', ['nautilus']),
    ('Inst shadow', []),
    ('Purg nautilus', ['nautilus']),
    *(('Remv ' + pkg, [pkg]) for pkg in protected),
]:
    try:
        check(change, expected)
    except ValueError:
        continue
    raise AssertionError(change)
print('PASS removal guard, protected packages, missing and unexpected changes')

sys.path.insert(0, str(repo / 'packages/saffroncore-recovery-update/root/usr/share/saffroncore-recovery-update'))
import online
feed = online.verify_catalog((repo / 'updates/releases.txt').read_bytes(),
                             Path(online.__file__).with_name('update-key.pem'))
for channel in ['stable', 'testing']:
    row = next(x for x in feed['releases'] if x['channel'] == channel and x['version'] == '2.2.0')
    pkg = repo / 'updates' / row['url']
    assert row['size'] == pkg.stat().st_size
    assert row['sha256'] == hashlib.sha256(pkg.read_bytes()).hexdigest()
    assert online.newer(row['version'], '2.2.0~beta4') and online.newer(row['version'], '2.1.0')
    assert not online.newer(row['version'], '2.2.0')
    if (repo / 'VERSION').read_text().strip() == '2.2.0':
        assert online.select_release(feed, channel) == row and row['status'] == 'active'
print('PASS both channels cover the 2.2.0 upgrade and disallow replay')
