#!/usr/bin/env python3
"""Build only the optional native development package. Does not publish/install."""
import argparse
from pathlib import Path
from package_notices import install_notice
import shutil
import subprocess
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('output', type=Path)
args = parser.parse_args()
source = Path(__file__).resolve().parents[1]
package = source/'packages/saffroncore-native-session'
version = (source/'VERSION').read_text().strip()
control = (package/'debian/control').read_text()
assert f'Version: {version}\n' in control, 'Run scripts/sync-version.py first'
args.output.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(prefix='saffroncore-native-') as temp:
    root = Path(temp)
    shutil.copytree(package/'root', root, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    (root/'DEBIAN').mkdir()
    shutil.copyfile(source/'scripts/native-apps.py', root/'usr/bin/saffroncore-switch-apps')
    # Keep local administrator edits/deletion through normal dpkg conffile rules.
    (root/'DEBIAN/conffiles').write_text('/etc/flatpak/remotes.d/flathub.flatpakrepo\n')
    docs = root/'usr/share/doc/saffroncore-native-session'
    docs.mkdir(parents=True)
    install_notice(docs)
    shutil.copyfile(source/'docs/NATIVE-2.2-PLAN.md', docs/'migration.md')
    shutil.copyfile(source/'docs/NATIVE-APPLICATIONS.md', docs/'applications.md')
    shutil.copyfile(source/'docs/NATIVE-DISPLAYS.md', docs/'displays.md')
    shutil.copyfile(source/'docs/NATIVE-NETWORK.md', docs/'network.md')
    shutil.copyfile(source/'docs/NATIVE-SCREEN-SHARING.md', docs/'screen-sharing.md')
    shutil.copyfile(source/'docs/NATIVE-INPUT.md', docs/'input.md')
    shutil.copyfile(source/'docs/NATIVE-BLUETOOTH.md', docs/'bluetooth.md')
    shutil.copyfile(source/'docs/NATIVE-TIME.md', docs/'time.md')
    installed_kib = sum((p.stat().st_size+1023)//1024 for p in root.rglob('*') if p.is_file())
    (root/'DEBIAN/control').write_text(control.replace('Architecture: all\n', f'Architecture: all\nInstalled-Size: {installed_kib}\n'))
    for path in root.rglob('*'):
        path.chmod(0o755 if path.is_dir() or 'usr/bin/' in path.as_posix() else 0o644)
    subprocess.run(['dpkg-deb', '--root-owner-group', '--build', str(root),
                    str(args.output/f'saffroncore-native-session_{version}_all.deb')], check=True)
