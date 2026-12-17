#!/usr/bin/python3
"""Build the optional SaffronCore sign-in theme; never select a display manager."""
import argparse,shutil,subprocess,tempfile
from pathlib import Path
from package_notices import install_notice
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('output',type=Path);args=parser.parse_args()
source=Path(__file__).resolve().parents[1]
package=source/'packages/saffroncore-greeter-theme'
version=(source/'VERSION').read_text().strip()
control=(package/'debian/control').read_text();assert f'Version: {version}\n' in control
args.output.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(prefix='saffroncore-greeter-') as temporary:
 staged=Path(temporary)/'package';shutil.copytree(package/'root',staged)
 docs=staged/'usr/share/doc/saffroncore-greeter-theme';docs.mkdir(parents=True)
 install_notice(docs)
 shutil.copyfile(source/'docs/NATIVE-GREETER.md',docs/'architecture.md')
 debian=staged/'DEBIAN';debian.mkdir()
 size=sum((path.stat().st_size+1023)//1024 for path in staged.rglob('*') if path.is_file())
 (debian/'control').write_text(control+f'Installed-Size: {size}\n')
 for path in staged.rglob('*'):path.chmod(0o755 if path.is_dir() else 0o644)
 subprocess.run(['dpkg-deb','--root-owner-group','--build',str(staged),
  str(args.output/f'saffroncore-greeter-theme_{version}_all.deb')],check=True)
