#!/usr/bin/env python3
"""Verify the trust boundary without installing packages or contacting GitHub."""
import base64
import datetime
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import urllib.request

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('online', root/'packages/saffron-recovery-update/root/usr/share/saffron-recovery-update/online.py')
online = importlib.util.module_from_spec(spec); spec.loader.exec_module(online)


class TrustTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.key = self.folder/'key'; self.public = self.folder/'public'
        subprocess.run(['openssl','genpkey','-algorithm','Ed25519','-out',str(self.key)],check=True,capture_output=True)
        subprocess.run(['openssl','pkey','-in',str(self.key),'-pubout','-out',str(self.public)],check=True,capture_output=True)
        self.meta = dict(schema=1,channel='testing',sequence=2,package='saffron-recovery-update',version='1.2.1-1',architecture='all',size=10,sha256='0'*64,url='https://api.github.com/repos/example/os/releases/assets/1',expires=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(days=1)).isoformat())

    def signed(self):
        payload=json.dumps(self.meta).encode(); (self.folder/'payload').write_bytes(payload)
        subprocess.run(['openssl','pkeyutl','-sign','-inkey',str(self.key),'-rawin','-in',str(self.folder/'payload'),'-out',str(self.folder/'sig')],check=True,capture_output=True)
        return json.dumps(dict(payload=base64.b64encode(payload).decode(),signature=base64.b64encode((self.folder/'sig').read_bytes()).decode())).encode()

    def test_valid_and_wrong_channel(self):
        data=self.signed()
        self.assertEqual(online.verify_envelope(data,'testing',self.public),self.meta)
        with self.assertRaises(ValueError): online.verify_envelope(data,'stable',self.public)

    def test_tampered_payload(self):
        data=json.loads(self.signed()); data['payload']=base64.b64encode(b'{}').decode()
        with self.assertRaises(ValueError): online.verify_envelope(json.dumps(data).encode(),key=self.public)

    def test_expired_and_invalid_size(self):
        self.meta['expires']='2020-01-01T00:00:00+00:00'
        with self.assertRaises(ValueError): online.verify_envelope(self.signed(),key=self.public)
        self.meta['expires']='2100-01-01T00:00:00+00:00'; self.meta['size']=online.LIMIT+1
        with self.assertRaises(ValueError): online.verify_envelope(self.signed(),key=self.public)

    def test_redirect_credentials(self):
        req=urllib.request.Request('https://api.github.com/a',headers={'Authorization':'Bearer test-only'})
        redirect=online.Redirects().redirect_request(req,None,302,'',{},'https://release-assets.githubusercontent.com/b')
        self.assertIsNone(redirect.get_header('Authorization'))
        with self.assertRaises(ValueError): online.Redirects().redirect_request(req,None,302,'',{},'http://example.com')


unittest.main()
