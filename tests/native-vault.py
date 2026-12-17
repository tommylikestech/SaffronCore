#!/usr/bin/python3
"""Non-destructive Vault checks against fresh throwaway stores in a QEMU guest."""
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile

assert os.geteuid() and Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
sys.path.insert(0, '/usr/share/saffroncore')
import file_protection as vault


def denied(action, key=''):
    try:
        vault.vault(action, key)
    except ValueError:
        return
    raise AssertionError(action + ' should have been refused')


def locked():
    assert not vault.PLAIN.is_mount() and not vault.vault_mounted()


with tempfile.TemporaryDirectory(dir=Path.home()) as tmp:
    tmp = Path(tmp)
    vault.VAULT = original = tmp/'original store'
    vault.PLAIN = clear = tmp/'clear view'
    key = secrets.token_urlsafe(32)
    name = secrets.token_hex(12) + '.txt'
    data = secrets.token_bytes(8192)
    try:
        denied('create', 'short')
        denied('create', key+'\n')
        vault.vault('create', key)
        denied('create', key)
        conf = original/'gocryptfs.conf'
        assert json.loads(conf.read_bytes())['ScryptObject']['N'] == 2**18
        denied('unlock', secrets.token_urlsafe(32))
        locked()
        vault.vault('unlock', key)
        assert vault.vault_mounted()
        assert (clear.stat().st_mode & 0o077) == (original.stat().st_mode & 0o077) == 0
        sample = clear/name
        sample.write_bytes(data)
        with sample.open('rb') as stream:
            denied('lock')
            assert vault.vault_mounted() and stream.read() == data
        vault.vault('lock')
        locked()
        assert not sample.exists()
        for file in original.iterdir():
            assert name not in file.name
            encrypted = file.read_bytes()
            assert data[:32] not in encrypted and key.encode() not in encrypted and name.encode() not in encrypted
        print('PASS restricted mount, busy refusal, encrypted content and names, empty view after lock')

        vault.VAULT = copied = tmp/'backup'
        shutil.copytree(original, copied)
        denied('unlock', secrets.token_urlsafe(32))
        locked()
        vault.vault('unlock', key)
        assert sample.read_bytes() == data
        vault.vault('lock')
        payload, = (file for file in copied.iterdir() if not file.name.startswith('gocryptfs.'))
        damaged = bytearray(payload.read_bytes())
        damaged[120] ^= 1
        payload.write_bytes(damaged)
        vault.vault('unlock', key)
        try:
            sample.read_bytes()
        except OSError:
            pass
        else:
            raise AssertionError('A modified block was accepted')
        vault.vault('lock')
        (copied/'gocryptfs.conf').unlink()
        denied('unlock', key)
        locked()
        print('PASS copy requires passphrase, intact backup readable, damaged block rejected, missing config refused')

        vault.VAULT = original
        clear.mkdir(mode=0o700, exist_ok=True)
        (clear/'unrelated').write_text('preserve')
        denied('unlock', key)
        assert (clear/'unrelated').read_text() == 'preserve'
        (clear/'unrelated').unlink()
        clear.rmdir()
        clear.symlink_to(copied)
        denied('unlock', key)
        assert not vault.vault_mounted()
        clear.unlink()
        vault.vault('unlock', key)
        assert sample.read_bytes() == data
        vault.vault('lock')
        vault.VAULT = tmp/'old'
        vault.private(vault.VAULT)
        subprocess.run(['/usr/bin/gocryptfs', '-q', '-init', str(vault.VAULT)],
                       input=key.encode()+b'\n', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        old = (vault.VAULT/'gocryptfs.conf').read_bytes()
        vault.vault('unlock', key)
        assert vault.vault_mounted()
        vault.vault('lock')
        assert (vault.VAULT/'gocryptfs.conf').read_bytes() == old
        print('PASS occupied and symlink paths refused, original intact, Beta 4 key format preserved')
    finally:
        if clear.is_mount():
            subprocess.run(['/usr/bin/fusermount3', '-u', str(clear)], check=True)
