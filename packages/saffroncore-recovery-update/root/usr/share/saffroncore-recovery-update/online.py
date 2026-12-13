#!/usr/bin/python3
"""Fetch and verify one ordinary HTTPS releases.txt and direct package files."""
import argparse
import base64
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request

DATA = Path(__file__).resolve().parent
LIMIT = 32 * 1024 * 1024
CATALOG_LIMIT = 1024 * 1024
FIELDS = ('channel', 'sequence', 'version', 'architecture', 'size', 'sha256', 'url', 'status')


def https_url(url):
    parsed = urllib.parse.urlsplit(url)
    if (parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password
            or parsed.fragment or any(c.isspace() or ord(c) < 32 for c in url)):
        raise ValueError('A plain HTTPS file URL without embedded credentials is required.')
    if parsed.hostname.lower().rstrip('.') == 'api.github.com':
        raise ValueError('GitHub API URLs are not supported. Use an HTTPS releases.txt or direct package URL.')
    return parsed.hostname.lower(), parsed.port or 443


class Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        origin = https_url(newurl)
        result = super().redirect_request(req, fp, code, msg, headers, newurl)
        if result and https_url(req.full_url) != origin:
            result.remove_header('Authorization')
        return result


def package_url(value, catalog_url=None):
    if re.fullmatch(r'packages/[A-Za-z0-9_.+\-]+\.deb', value):
        return urllib.parse.urljoin(catalog_url, value) if catalog_url else value
    https_url(value)
    return value


def fetch(url, token='', limit=CATALOG_LIMIT, credential_origin=None):
    origin = https_url(url)
    headers = {'Accept': 'text/plain, application/octet-stream', 'User-Agent': 'SaffronCore-Version-One'}
    if token and origin == credential_origin:
        headers['Authorization'] = 'Bearer ' + token
    try:
        with urllib.request.build_opener(Redirects()).open(urllib.request.Request(url, headers=headers), timeout=45) as response:
            data = response.read(limit + 1)
    except urllib.error.HTTPError as error:
        raise RuntimeError(f'Update file unavailable (HTTP {error.code}). Check the HTTPS host/access token or use USB.') from None
    if len(data) > limit:
        raise ValueError('Download exceeded its size limit.')
    return data


def verify_catalog(data, key=DATA / 'update-key.pem', allow_expired=False):
    if len(data) > CATALOG_LIMIT:
        raise ValueError('Oversized release list.')
    try:
        payload, encoded = data.rsplit(b'signature\t', 1)
        signature = base64.b64decode(encoded.strip(), validate=True)
        if not payload.endswith(b'\n') or len(signature) != 64:
            raise ValueError()
    except ValueError:
        raise ValueError('The release list is missing its signature.') from None
    with tempfile.TemporaryDirectory(prefix='saffroncore-signature-') as temp:
        folder = Path(temp)
        (folder / 'payload').write_bytes(payload)
        (folder / 'signature').write_bytes(signature)
        result = subprocess.run(['openssl', 'pkeyutl', '-verify', '-pubin', '-inkey', str(key), '-rawin',
                                 '-in', str(folder / 'payload'), '-sigfile', str(folder / 'signature')], capture_output=True)
        if result.returncode:
            raise ValueError('The release-list signature is invalid. Nothing will be installed.')
    lines = payload.decode('utf-8').splitlines()
    if len(lines) < 3 or lines[0] != 'SAFFRONCORE-RELEASES 2' or not lines[1].startswith('sequence\t') or not lines[2].startswith('expires\t'):
        raise ValueError('Unsupported release-list format.')
    sequence = int(lines[1].split('\t')[1])
    expires = datetime.datetime.fromisoformat(lines[2].split('\t')[1])
    if sequence < 1 or expires.tzinfo is None or (not allow_expired and expires <= datetime.datetime.now(datetime.timezone.utc)):
        raise ValueError('The release list has expired or has an invalid sequence. Try a current feed or USB.')
    releases, seen, sequences = [], set(), set()
    for line in lines[3:]:
        if line.startswith('#') or not line:
            continue
        parts = line.split('\t')
        if len(parts) != 9 or parts[0] != 'release':
            raise ValueError('Malformed release row.')
        meta = dict(zip(FIELDS, parts[1:]))
        meta['sequence'], meta['size'] = int(meta['sequence']), int(meta['size'])
        identity = (meta['channel'], meta['version'])
        if (meta['channel'] not in ('testing', 'stable') or meta['status'] not in ('active', 'withdrawn')
                or meta['architecture'] != 'all' or not 1 <= meta['sequence'] <= sequence
                or not 1 <= meta['size'] <= LIMIT or not re.fullmatch('[0-9a-f]{64}', meta['sha256'])
                or not re.fullmatch(r'[0-9][0-9A-Za-z.+:~\-]{0,80}', meta['version'])
                or identity in seen or meta['sequence'] in sequences):
            raise ValueError('Invalid or duplicate release metadata.')
        package_url(meta['url'])
        seen.add(identity); sequences.add(meta['sequence'])
        meta.update(package='saffroncore-recovery-update', catalog_sequence=sequence)
        releases.append(meta)
    return {'sequence': sequence, 'expires': expires.isoformat(), 'releases': releases}


def select_release(catalog, channel):
    if channel not in ('testing', 'stable'):
        raise ValueError('Unknown update channel.')
    selected = None
    for release in catalog['releases']:
        if release['channel'] == channel and release['status'] == 'active':
            if selected is None or newer(release['version'], selected['version']):
                selected = release
    return selected


def newer(version, installed):
    return subprocess.run(['dpkg', '--compare-versions', version, 'gt', installed], check=False).returncode == 0


def feed_url():
    return json.loads((DATA / 'updates.json').read_text()).get('catalog_url', '')


def check(channel, token='', url=None):
    url = url or feed_url()
    if not url:
        raise ValueError('No release-list host is configured. Use the USB update package or check for Debian packages.')
    data = fetch(url, token, credential_origin=https_url(url))
    catalog = verify_catalog(data)
    return select_release(catalog, channel), data


def download(channel, token, destination, url=None):
    url = url or feed_url()
    meta, catalog = check(channel, token, url)
    if meta is None:
        raise ValueError('There is no active SaffronCore release in this channel.')
    payload = fetch(package_url(meta['url'], url), token, meta['size'], credential_origin=https_url(url))
    if len(payload) != meta['size'] or hashlib.sha256(payload).hexdigest() != meta['sha256']:
        raise ValueError('Downloaded package is incomplete or damaged.')
    destination.mkdir(mode=0o700, parents=True, exist_ok=True)
    for name, data in [('update.deb', payload), ('releases.txt', catalog), ('channel.txt', channel.encode())]:
        fd, temporary = tempfile.mkstemp(prefix='.new-', dir=destination)
        with os.fdopen(fd, 'wb') as output:
            output.write(data); output.flush(); os.fsync(output.fileno())
        os.replace(temporary, destination / name)
    return meta


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--channel', choices=['testing', 'stable'], default='stable')
    parser.add_argument('--url', help='HTTPS URL of releases.txt')
    parser.add_argument('--token-stdin', action='store_true', help='Private hosting access token, sent only to the release-list origin')
    parser.add_argument('--download', type=Path)
    args = parser.parse_args()
    import sys
    try:
        token = sys.stdin.readline().strip() if args.token_stdin else ''
        result = download(args.channel, token, args.download, args.url) if args.download else check(args.channel, token, args.url)[0]
        print(json.dumps(result, indent=2))
    except Exception as error:
        print('Online update stopped:', error, file=sys.stderr)
        sys.exit(1)
