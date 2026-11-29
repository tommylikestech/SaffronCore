#!/usr/bin/python3
"""Signed static-feed updates. No release-list polling; USB remains recommended."""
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


class Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlparse(newurl).scheme != 'https':
            raise ValueError('Refusing a non-HTTPS redirect.')
        result = super().redirect_request(req, fp, code, msg, headers, newurl)
        if result and urllib.parse.urlparse(req.full_url).netloc != urllib.parse.urlparse(newurl).netloc:
            result.remove_header('Authorization')
        return result


def fetch(url, token='', limit=131072, accept='application/vnd.github.raw+json'):
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != 'https' or parsed.username or parsed.password:
        raise ValueError('Update URLs must use HTTPS.')
    headers = {'Accept': accept, 'User-Agent': 'Saffron-Version-One'}
    if token and parsed.hostname == 'api.github.com':
        headers['Authorization'] = 'Bearer ' + token
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.build_opener(Redirects()).open(request, timeout=45) as response:
            data = response.read(limit + 1)
    except urllib.error.HTTPError as error:
        if error.code in (401, 403, 404):
            raise RuntimeError('The private feed is unavailable or access was denied. Use a token with Contents: read for this repository, or use USB.') from None
        raise RuntimeError(f'Update server returned HTTP {error.code}. Try USB instead.') from None
    if len(data) > limit:
        raise ValueError('Download exceeded its size limit.')
    return data


def verify_envelope(envelope, channel=None, key=DATA / 'update-key.pem'):
    if len(envelope) > 131072:
        raise ValueError('Oversized update manifest.')
    value = json.loads(envelope)
    payload = base64.b64decode(value['payload'], validate=True)
    signature = base64.b64decode(value['signature'], validate=True)
    if len(payload) > 65536 or len(signature) != 64:
        raise ValueError('Invalid signed manifest size.')
    with tempfile.TemporaryDirectory(prefix='saffron-signature-') as temp:
        folder = Path(temp)
        (folder / 'payload').write_bytes(payload); (folder / 'signature').write_bytes(signature)
        result = subprocess.run(['openssl', 'pkeyutl', '-verify', '-pubin', '-inkey', str(key), '-rawin',
                                 '-in', str(folder / 'payload'), '-sigfile', str(folder / 'signature')], capture_output=True)
        if result.returncode:
            raise ValueError('The update signature is invalid. Nothing will be installed.')
    meta = json.loads(payload)
    if meta.get('schema') != 1 or meta.get('channel') not in ('testing', 'stable') or (channel and meta['channel'] != channel):
        raise ValueError('Unexpected update channel or manifest format.')
    if type(meta.get('sequence')) is not int or meta['sequence'] < 1:
        raise ValueError('Invalid update sequence.')
    expires = datetime.datetime.fromisoformat(meta['expires'])
    if expires.tzinfo is None or expires <= datetime.datetime.now(datetime.timezone.utc):
        raise ValueError('This update manifest has expired. Use a current USB update or try later.')
    if not re.fullmatch(r'[0-9][0-9A-Za-z.+:~\-]{0,80}', meta['version']):
        raise ValueError('Invalid package version.')
    if meta.get('package') != 'saffron-recovery-update' or meta.get('architecture') != 'all':
        raise ValueError('Unexpected update package.')
    if type(meta.get('size')) is not int or not 1 <= meta['size'] <= LIMIT or not re.fullmatch('[0-9a-f]{64}', meta['sha256']):
        raise ValueError('Invalid package size or checksum.')
    if urllib.parse.urlparse(meta['url']).scheme != 'https':
        raise ValueError('An HTTPS package URL is required.')
    return meta


def check(channel, token=''):
    config = json.loads((DATA / 'updates.json').read_text())
    envelope = fetch(config['channels'][channel], token)
    meta = verify_envelope(envelope, channel)
    return meta, envelope


def download(channel, token, destination):
    meta, envelope = check(channel, token)
    payload = fetch(meta['url'], token, meta['size'], 'application/octet-stream')
    if len(payload) != meta['size'] or hashlib.sha256(payload).hexdigest() != meta['sha256']:
        raise ValueError('Downloaded package is incomplete or damaged.')
    destination.mkdir(mode=0o700, parents=True, exist_ok=True)
    for name, data in [('update.deb', payload), ('envelope.json', envelope)]:
        fd, temporary = tempfile.mkstemp(prefix='.new-', dir=destination)
        path = Path(temporary)
        with os.fdopen(fd, 'wb') as output:
            output.write(data); output.flush(); os.fsync(output.fileno())
        os.replace(path, destination / name)
    return meta


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--channel', choices=['testing', 'stable'], default='testing')
    parser.add_argument('--token-stdin', action='store_true')
    parser.add_argument('--download', type=Path)
    args = parser.parse_args()
    import sys
    try:
        token = sys.stdin.readline().strip() if args.token_stdin else ''
        result = download(args.channel, token, args.download) if args.download else check(args.channel, token)[0]
        print(json.dumps(result, indent=2))
    except Exception as error:
        print('Online update stopped:', error, file=sys.stderr)
        sys.exit(1)
