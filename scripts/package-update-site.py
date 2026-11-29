#!/usr/bin/env python3
"""Bundle releases.txt and every listed package as a portable static HTTPS directory."""
import argparse
import hashlib
from pathlib import Path
import shutil
import sys
import zipfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'packages/saffroncore-recovery-update/root/usr/share/saffroncore-recovery-update'))
from online import verify_catalog

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('catalog', type=Path)
parser.add_argument('output', type=Path)
parser.add_argument('--packages', type=Path, action='append', required=True, help='Directory to search for listed .deb files; repeat as needed')
args = parser.parse_args()
data = args.catalog.read_bytes()
catalog = verify_catalog(data)
verified = {}
for release in catalog['releases']:
    location = release['url']
    if not location.startswith('packages/'):
        parser.error('A portable site requires packages/NAME.deb locations in every release row')
    candidates = [folder / Path(location).name for folder in args.packages]
    match = next((p for p in candidates if p.is_file() and p.stat().st_size == release['size']
                  and hashlib.sha256(p.read_bytes()).hexdigest() == release['sha256']), None)
    if match is None:
        parser.error('Missing or damaged listed package: ' + location)
    verified[location] = match
args.output.mkdir(parents=True, exist_ok=True)
(args.output / 'packages').mkdir(exist_ok=True)
for location, source in verified.items():
    shutil.copyfile(source, args.output / location)
(args.output / 'releases.txt').write_bytes(data)
readme = ('SaffronCore Version 1 First Release — static update files\n\n'
          'Keep private until the owner authorizes publication. Serve this directory\n'
          'over HTTPS. Enter https://YOUR-HOST/releases.txt in SaffronCore System Update.\n'
          'No GitHub API, CGI, database or application server is needed. If protected,\n'
          'configure your web server to require a bearer token for the entire directory.\n'
          'Never put the signing private key or hosting credentials in this directory.\n'
          'Do not edit releases.txt after signing. Upload packages first, catalog last.\n'
          'The app selects active builds for its chosen channel; withdrawn files are\n'
          'retained for complete release history and are not selected for installation.\n'
          'This archive is not a live host. Hosting limits still apply. USB recommended.\n')
(args.output / 'README.txt').write_text(readme)
names = ['releases.txt', 'README.txt', *sorted(verified)]
(args.output / 'SHA256SUMS').write_text(''.join(hashlib.sha256((args.output / name).read_bytes()).hexdigest() + '  ' + name + '\n' for name in names))
with zipfile.ZipFile(args.output.with_suffix('.zip'), 'w', compression=zipfile.ZIP_DEFLATED) as archive:
    for name in [*names, 'SHA256SUMS']:
        archive.write(args.output / name, name)
print('Complete static hosting bundle:', args.output.with_suffix('.zip'))
