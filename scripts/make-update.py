#!/usr/bin/env python3
"""Create a single Bash update file from a reviewed SaffronCore desktop package."""
import argparse
import base64
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import zipfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('package', type=Path)
parser.add_argument('output', type=Path)
parser.add_argument('--bundle', type=Path, help='Also create this complete folder and an adjacent ZIP')
args = parser.parse_args()
package = args.package.resolve()
def field(name):
    return subprocess.check_output(['dpkg-deb', '-f', str(package), name], text=True).strip()
if field('Package') != 'saffroncore-desktop' or field('Architecture') != 'all':
    parser.error('Expected an architecture-independent saffroncore-desktop package')
version = field('Version')
if not re.fullmatch(r'[0-9][0-9A-Za-z.+:~\-]*', version):
    parser.error('Invalid Debian version')
payload = package.read_bytes()
template = Path(__file__).with_name('update-local.sh.in').read_text()
content = template.replace('@VERSION@', version).replace('@SHA256@', hashlib.sha256(payload).hexdigest())
embedded = "    base64 --decode > \"$PACKAGE\" <<'SAFFRONCORE_DEB_BASE64'\n"
embedded += base64.encodebytes(payload).decode().rstrip() + '\nSAFFRONCORE_DEB_BASE64'
content = content.replace('@UNPACK_PAYLOAD@', embedded)
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(content, newline='\n')
args.output.chmod(0o755)
subprocess.run(['bash', '-n', str(args.output)], check=True)
checksum = hashlib.sha256(args.output.read_bytes()).hexdigest()
args.output.with_name(args.output.name + '.sha256').write_text(f'{checksum}  {args.output.name}\n')
print(f'Created {args.output} ({args.output.stat().st_size:,} bytes)')
print(f'Contains saffroncore-desktop {version}; SHA-256 {checksum}')

if args.bundle:
    folder = args.bundle.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    package_name = f'saffroncore-desktop_{version}_all.deb'
    shutil.copyfile(package, folder / package_name)
    external = template.replace('@VERSION@', version).replace('@SHA256@', hashlib.sha256(payload).hexdigest())
    external = external.replace('@UNPACK_PAYLOAD@', f'    cp -- "$SCRIPT_DIR/{package_name}" "$PACKAGE"')
    (folder / 'install-saffroncore.sh').write_text(external, newline='\n')
    for name in ('INSTALL.sh', 'CHECK.sh', 'DIAGNOSE.sh', 'README.txt'):
        shutil.copyfile(Path(__file__).with_name('update-bundle') / name, folder / name)
    shutil.copyfile(Path(__file__).resolve().parent.parent / 'LICENSE', folder / 'LICENSE')
    contents = subprocess.check_output(['dpkg-deb', '--contents', str(package)], text=True)
    (folder / 'PACKAGE-FILES.txt').write_text(contents, newline='\n')
    expected = {package_name, 'install-saffroncore.sh', 'INSTALL.sh', 'CHECK.sh', 'DIAGNOSE.sh',
                'README.txt', 'LICENSE', 'PACKAGE-FILES.txt', 'SHA256SUMS'}
    unexpected = {p.name for p in folder.iterdir()} - expected
    if unexpected:
        parser.error(f'Unexpected files in bundle directory: {sorted(unexpected)}')
    for path in folder.glob('*.sh'):
        path.chmod(0o755)
        subprocess.run(['bash', '-n', str(path)], check=True)
    files = sorted(p for p in folder.iterdir() if p.name != 'SHA256SUMS')
    (folder / 'SHA256SUMS').write_text(''.join(
        f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n' for p in files), newline='\n')
    archive = folder.with_name(folder.name + '.zip')
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as output:
        for path in sorted(folder.iterdir()):
            output.write(path, arcname=f'{folder.name}/{path.name}')
    archive.with_name(archive.name + '.sha256').write_text(
        f'{hashlib.sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n', newline='\n')
    print(f'Complete bundle: {archive} ({archive.stat().st_size:,} bytes, {len(expected)} files)')
