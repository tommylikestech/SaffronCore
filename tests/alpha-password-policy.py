"""Exercise the installed password validator and real yescrypt implementation."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import ctypes
import json
import sys

assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
sys.path.insert(0, '/usr/share/saffroncore')
from accounts import password_hash

for value in ('', 'abc', '\0abc', 'x' * 257):
    try:
        password_hash(value)
    except ValueError:
        pass
    else:
        raise AssertionError('An invalid password was accepted')

passwords = ['T' + str(n).zfill(3) for n in range(32)]
with ThreadPoolExecutor(max_workers=8) as pool:
    hashes = list(pool.map(password_hash, passwords))
library = ctypes.CDLL('libcrypt.so.1')
library.crypt.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
library.crypt.restype = ctypes.c_char_p
assert len(set(hashes)) == len(hashes)
for password, hashed in zip(passwords, hashes):
    assert hashed.startswith('$y$')
    assert library.crypt(password.encode(), hashed.encode()).decode() == hashed
print(json.dumps({'invalid_passwords_rejected': 4, 'four_character_hashes_verified': 32,
                  'parallel_dialog_hashing': 'passed', 'algorithm': 'yescrypt'}))
