#!/usr/bin/env python3
"""Trust-boundary and real HTTPS static-file transport tests (no package installs)."""
import base64
import datetime
import hashlib
import http.server
import importlib.util
import json
from pathlib import Path
import ssl
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch
import urllib.request

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('online', root / 'packages/saffroncore-recovery-update/root/usr/share/saffroncore-recovery-update/online.py')
online = importlib.util.module_from_spec(spec); spec.loader.exec_module(online)


class TrustTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.key, self.public = self.folder / 'key', self.folder / 'public'
        subprocess.run(['openssl', 'genpkey', '-algorithm', 'Ed25519', '-out', str(self.key)], check=True, capture_output=True)
        subprocess.run(['openssl', 'pkey', '-in', str(self.key), '-pubout', '-out', str(self.public)], check=True, capture_output=True)
        self.expires = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1)).isoformat()
        self.releases = [dict(channel='stable', sequence=1, version='1.2.0-1', architecture='all', size=10,
                              sha256='0' * 64, url='https://updates.example.test/base.deb', status='active'),
                         dict(channel='testing', sequence=2, version='1.2.5-1', architecture='all', size=10,
                              sha256='0' * 64, url='https://updates.example.test/test.deb', status='active')]

    def signed(self):
        lines = ['SAFFRONCORE-RELEASES 2', 'sequence\t9', 'expires\t' + self.expires]
        lines += ['release\t' + '\t'.join(str(r[f]) for f in online.FIELDS) for r in self.releases]
        data = ('\n'.join(lines) + '\n').encode()
        (self.folder / 'payload').write_bytes(data)
        subprocess.run(['openssl', 'pkeyutl', '-sign', '-inkey', str(self.key), '-rawin', '-in',
                        str(self.folder / 'payload'), '-out', str(self.folder / 'sig')], check=True, capture_output=True)
        return data + b'signature\t' + base64.b64encode((self.folder / 'sig').read_bytes()) + b'\n'

    def verify(self):
        return online.verify_catalog(self.signed(), self.public)

    def test_channel_isolation_and_history(self):
        catalog = self.verify()
        self.assertEqual(online.select_release(catalog, 'stable')['version'], '1.2.0-1')
        self.assertEqual(online.select_release(catalog, 'testing')['version'], '1.2.5-1')
        self.releases.append(dict(self.releases[1], version='1.2.10-1', sequence=3))
        self.assertEqual(online.select_release(self.verify(), 'testing')['version'], '1.2.10-1')
        self.releases[-1]['status'] = 'withdrawn'
        self.assertEqual(online.select_release(self.verify(), 'testing')['version'], '1.2.5-1')
        self.releases[1]['status'] = 'withdrawn'
        self.assertIsNone(online.select_release(self.verify(), 'testing'))

    def test_tamper_and_unsigned(self):
        data = self.signed().replace(b'1.2.5-1', b'1.2.10-1')
        with self.assertRaisesRegex(ValueError, 'signature'): online.verify_catalog(data, self.public)
        with self.assertRaisesRegex(ValueError, 'signature'): online.verify_catalog(b'no signature', self.public)

    def test_expired_invalid_duplicate_and_api(self):
        self.expires = '2020-01-01T00:00:00+00:00'
        with self.assertRaises(ValueError): self.verify()
        self.expires = '2100-01-01T00:00:00+00:00'
        self.releases[1]['size'] = online.LIMIT + 1
        with self.assertRaises(ValueError): self.verify()
        self.releases[1]['size'] = 10
        self.releases[1]['url'] = 'https://api.github.com/repos/os/assets/1'
        with self.assertRaises(ValueError): self.verify()
        self.releases[1]['url'] = 'https://updates.example.test/test.deb'
        self.releases.append(dict(self.releases[1]))
        with self.assertRaises(ValueError): self.verify()

    def test_redirect_credentials_and_rejected_schemes(self):
        req = urllib.request.Request('https://updates.example.test/a', headers={'Authorization': 'Bearer test-only'})
        redirected = online.Redirects().redirect_request(req, None, 302, '', {}, 'https://cdn.example.test/b')
        self.assertIsNone(redirected.get_header('Authorization'))
        for url in ['http://example.test', 'file:///etc/passwd', 'https://user:secret@example.test/a', 'https://api.github.com/a']:
            with self.assertRaises(ValueError): online.Redirects().redirect_request(req, None, 302, '', {}, url)
        same = online.Redirects().redirect_request(req, None, 302, '', {}, 'https://updates.example.test/b')
        self.assertEqual(same.get_header('Authorization'), 'Bearer test-only')

    def test_real_https_file_requests_and_corrupt_download(self):
        requests, files = [], {}
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                requests.append((self.path, self.headers.get('Authorization')))
                if self.path not in files:
                    self.send_error(404); return
                self.send_response(200); self.end_headers(); self.wfile.write(files[self.path])
            def log_message(self, *_): pass
        cert, tlskey = self.folder / 'cert.pem', self.folder / 'tlskey.pem'
        subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', str(tlskey),
                        '-out', str(cert), '-days', '1', '-subj', '/CN=localhost', '-addext', 'subjectAltName=DNS:localhost'], check=True, capture_output=True)
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); context.load_cert_chain(cert, tlskey)
        server.socket = context.wrap_socket(server.socket, server_side=True)
        worker = threading.Thread(target=server.serve_forever, daemon=True); worker.start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        base = f'https://localhost:{server.server_port}'
        package = b'test package bytes'
        self.releases[1].update(url='packages/update.deb', size=len(package), sha256=hashlib.sha256(package).hexdigest())
        files.update({'/releases.txt': self.signed(), '/packages/update.deb': package})
        original = online.verify_catalog
        with patch('ssl._create_default_https_context', lambda: ssl.create_default_context(cafile=str(cert))), \
             patch.object(online, 'verify_catalog', lambda data: original(data, self.public)):
            meta = online.download('testing', 'test-token', self.folder / 'download', base + '/releases.txt')
            self.assertEqual(meta['version'], '1.2.5-1')
            self.assertEqual(requests, [('/releases.txt', 'Bearer test-token'), ('/packages/update.deb', 'Bearer test-token')])
            self.assertEqual((self.folder / 'download/update.deb').read_bytes(), package)
            files['/packages/update.deb'] = b'X' * len(package)
            with self.assertRaisesRegex(ValueError, 'damaged'): online.download('testing', '', self.folder / 'bad', base + '/releases.txt')
            self.assertFalse((self.folder / 'bad/update.deb').exists())
            with self.assertRaisesRegex(ValueError, 'size limit'): online.fetch(base + '/releases.txt', limit=10)
            with self.assertRaisesRegex(RuntimeError, '404'): online.fetch(base + '/missing.txt')


unittest.main()
