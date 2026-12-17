#!/usr/bin/python3
"""Build the opt-in native profile; do not switch or restart a display manager."""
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
package = source/'packages/saffroncore-native-desktop'
version = (source/'VERSION').read_text().strip()
control = (package/'debian/control').read_text()
assert f'Version: {version}\n' in control
args.output.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(prefix='saffroncore-native-profile-') as temp:
    root = Path(temp)
    shutil.copytree(package/'root', root, dirs_exist_ok=True)
    shutil.copytree(package/'debian', root/'DEBIAN')
    (root/'DEBIAN/conffiles').write_text('/etc/sddm.conf.d/20-saffroncore-native.conf\n')
    docs = root/'usr/share/doc/saffroncore-native-desktop'
    docs.mkdir(parents=True)
    install_notice(docs)
    shutil.copyfile(source/'docs/NATIVE-GNOME-RETIREMENT.md', docs/'migration.md')
    for path in root.rglob('*'):
        path.chmod(0o755 if path.is_dir() else 0o644)
    subprocess.run(['dpkg-deb','--root-owner-group','--build',str(root),
                    str(args.output/f'saffroncore-native-desktop_{version}_all.deb')],check=True)
