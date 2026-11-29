#!/usr/bin/env python3
"""Sign a static update envelope using the maintainer's external Ed25519 key."""
import argparse
import base64
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('package', type=Path); p.add_argument('output', type=Path)
p.add_argument('--key', required=True, type=Path); p.add_argument('--url', required=True)
p.add_argument('--channel', choices=['testing', 'stable'], required=True)
p.add_argument('--sequence', type=int, required=True)
a = p.parse_args()
field = lambda name: subprocess.check_output(['dpkg-deb', '-f', str(a.package), name], text=True).strip()
meta = {'schema': 1, 'channel': a.channel, 'sequence': a.sequence, 'package': field('Package'),
        'version': field('Version'), 'architecture': field('Architecture'), 'url': a.url,
        'size': a.package.stat().st_size, 'sha256': hashlib.sha256(a.package.read_bytes()).hexdigest(),
        'expires': (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=90)).isoformat()}
payload = json.dumps(meta, sort_keys=True, separators=(',', ':')).encode()
with tempfile.TemporaryDirectory() as temp:
    f = Path(temp); (f / 'payload').write_bytes(payload)
    subprocess.run(['openssl', 'pkeyutl', '-sign', '-inkey', str(a.key), '-rawin', '-in', str(f / 'payload'), '-out', str(f / 'sig')], check=True)
    envelope = {'payload': base64.b64encode(payload).decode(), 'signature': base64.b64encode((f / 'sig').read_bytes()).decode()}
a.output.parent.mkdir(parents=True, exist_ok=True)
a.output.write_text(json.dumps(envelope, indent=2) + '\n')
