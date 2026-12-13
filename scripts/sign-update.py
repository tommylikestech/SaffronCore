#!/usr/bin/env python3
"""Append a release to a signed, readable releases.txt without using any API."""
import argparse
import base64
import datetime
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'packages/saffroncore-recovery-update/root/usr/share/saffroncore-recovery-update'))
from online import FIELDS, package_url, verify_catalog


def main():
    if '~alpha' in (Path(__file__).resolve().parents[1] / 'VERSION').read_text():
        raise SystemExit('Internal alpha: public feed signing is disabled in this isolated tree.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path, nargs='?')
    parser.add_argument('output', type=Path)
    parser.add_argument('--key', required=True, type=Path)
    parser.add_argument('--url', help='Direct HTTPS .deb URL or packages/NAME.deb relative to releases.txt')
    parser.add_argument('--channel', choices=['testing', 'stable'])
    parser.add_argument('--sequence', type=int, required=True)
    parser.add_argument('--history', type=Path, help='Previously signed releases.txt to retain')
    parser.add_argument('--withdraw', action='append', default=[], metavar='CHANNEL:VERSION')
    parser.add_argument('--remove', action='append', default=[], metavar='CHANNEL:VERSION',
                        help='Remove an explicitly retired release from the newly signed catalog')
    parser.add_argument('--status', choices=['active', 'withdrawn'], default='active')
    parser.add_argument('--renew', action='store_true', help='Renew the signed history without appending a release')
    args = parser.parse_args()
    if args.renew and not args.history:
        parser.error('--renew requires --history')
    if not args.renew and not (args.package and args.url and args.channel):
        parser.error('A package, --url and --channel are required to append a release')
    def field(name):
        return subprocess.check_output(['dpkg-deb', '-f', str(args.package), name], text=True).strip()
    release = None
    if not args.renew:
        package_url(args.url)
        if field('Package') != 'saffroncore-recovery-update' or field('Architecture') != 'all':
            parser.error('Expected a complete saffroncore-recovery-update all-architecture .deb')
        if '~alpha' in field('Version') or ('~beta' in field('Version') and args.channel != 'testing'):
            parser.error('Only Testing may offer a beta. Internal alphas cannot be published.')
        release = dict(channel=args.channel, sequence=args.sequence, version=field('Version'), architecture='all',
                       size=args.package.stat().st_size, sha256=hashlib.sha256(args.package.read_bytes()).hexdigest(),
                       url=args.url, status=args.status)
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        subprocess.run(['openssl', 'pkey', '-in', str(args.key), '-pubout', '-out', str(folder / 'public')], check=True, capture_output=True)
        releases = []
        if args.history:
            prior = verify_catalog(args.history.read_bytes(), folder / 'public', allow_expired=True)
            if args.sequence <= prior['sequence']:
                parser.error('Sequence must be greater than the previous catalog sequence')
            releases = [item for item in prior['releases']
                        if item['channel'] + ':' + item['version'] not in args.remove]
        for item in releases:
            if item['channel'] + ':' + item['version'] in args.withdraw:
                item['status'] = 'withdrawn'
        if release:
            releases.append(release)
        expires = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=90)).isoformat()
        lines = ['SAFFRONCORE-RELEASES 2', 'sequence\t' + str(args.sequence), 'expires\t' + expires,
                 '# release\t' + '\t'.join(FIELDS)]
        lines += ['release\t' + '\t'.join(str(item[key]) for key in FIELDS) for item in releases]
        payload = ('\n'.join(lines) + '\n').encode()
        (folder / 'payload').write_bytes(payload)
        subprocess.run(['openssl', 'pkeyutl', '-sign', '-inkey', str(args.key), '-rawin',
                        '-in', str(folder / 'payload'), '-out', str(folder / 'signature')], check=True)
        data = payload + b'signature\t' + base64.b64encode((folder / 'signature').read_bytes()) + b'\n'
        verify_catalog(data, folder / 'public')
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(data)
        print('Signed release history:', args.output)


if __name__ == '__main__':
    main()
