"""Per-user File Check storage and Vault operations. Never run with elevation."""
import fcntl
import json
import os
from pathlib import Path
import secrets
import stat
import subprocess
import tempfile
import time

DATA = Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share') / 'saffroncore'
HOLD = DATA / 'file-check'
VAULT = DATA / 'vault'
PLAIN = Path('/run/user') / str(os.getuid()) / 'SaffronCore Vault'
UNIT = 'saffroncore-downloads.service'
DATABASE = Path('/var/lib/clamav')
MIB = 1024 * 1024
MAX_SIZE = 1024 * MIB
RETRYABLE = {'large', 'database', 'limited', 'error'}
TOOLS = {'downloads': ('clamscan', 'bwrap', 'freshclam'), 'vault': ('gocryptfs', 'fusermount3')}


def available(tool):
    return all(os.access('/usr/bin/' + name, os.X_OK) for name in TOOLS[tool])


def private(path):
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    st = path.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
        raise ValueError('A private folder is unavailable. Check its ownership and permissions.')


def downloads():
    from gi.repository import GLib
    raw = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD)
    folder = Path(raw) if raw else Path.home()/'Downloads'
    if not folder.is_absolute() or folder.is_symlink() or folder.resolve() == Path.home().resolve():
        raise ValueError('Choose a separate local Downloads folder in your user directories.')
    folder.mkdir(mode=0o700, exist_ok=True)
    st = folder.stat()
    if st.st_uid != os.getuid() or st.st_mode & 0o022 or st.st_dev != HOLD.stat().st_dev:
        raise ValueError('Downloads must be private to your account and on the same drive as File Check.')
    return folder


def definitions_ready():
    # FreshClam replaces the daily file. Do not accept a missing or abandoned database.
    def valid(name, daily=False):
        for ext in ('.cld', '.cvd'):
            try:
                st = (DATABASE/(name+ext)).lstat()
                if (stat.S_ISREG(st.st_mode) and st.st_size > 512 and
                        (not daily or -86400 < time.time()-st.st_mtime < 7*86400)):
                    return True
            except OSError:
                pass
        return False
    return valid('main') and valid('daily', True)


def item_path(key):
    if len(key) != 32 or any(c not in '0123456789abcdef' for c in key):
        raise ValueError('Invalid review item.')
    return HOLD / key


def regular(info):
    return stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1


def identity(st):
    return [st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns]


def save(folder, record):
    with tempfile.NamedTemporaryFile(dir=folder, mode='w', delete=False) as stream:
        json.dump(record, stream)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(stream.name, folder/'record')


def read(key):
    folder = item_path(key)
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError('This file is no longer waiting for review.')
    with (folder/'record').open('rb') as stream:
        record = json.loads(stream.read(8192))
    name = record['name']
    if not name or name in ('.', '..') or '/' in name or '\0' in name:
        raise ValueError('Invalid download name.')
    return record


def items():
    if not HOLD.exists():
        return
    with os.scandir(HOLD) as entries:
        for entry in entries:
            if entry.is_dir(follow_symlinks=False):
                try:
                    record = read(entry.name)
                    if (Path(entry.path)/'payload').is_file():
                        yield entry.name, record
                except (ValueError, OSError, KeyError, TypeError):
                    continue


def hold(source, expected):
    """Persist the name before moving. Never copy across filesystems or run the file."""
    key = secrets.token_hex(16)
    folder = item_path(key)
    folder.mkdir(mode=0o700)
    payload = folder/'payload'
    record = dict(name=source.name, state='waiting', token=secrets.token_hex(16))
    try:
        save(folder, record)
        if identity(source.lstat()) != identity(expected) or not regular(expected):
            raise ValueError('The download changed.')
        os.rename(source, payload)
    except Exception:
        (folder/'record').unlink(missing_ok=True)
        folder.rmdir()
        raise
    info = payload.lstat()
    if not regular(info) or (info.st_dev, info.st_ino) != (expected.st_dev, expected.st_ino):
        record['state'] = 'changed'
        save(folder, record)
        return key
    os.chmod(payload, 0o600, follow_symlinks=False)
    record['identity'] = identity(payload.lstat())
    save(folder, record)
    return key


def decision(key, token, action, target=None):
    """Check the displayed decision again. Hard-link publication cannot overwrite another download."""
    folder = item_path(key)
    payload = folder/'payload'
    fd = os.open(payload, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        record = read(key)
        info = os.fstat(fd)
        if record['state'] == 'changed' and action != 'delete':
            raise ValueError('A changed file cannot be released.')
        if (record['token'] != token or not regular(info) or identity(info) != identity(payload.lstat())
                or record.get('identity') != identity(info)):
            raise ValueError('File changed. Inspect the held item before proceeding.')
        if action == 'keep':
            dest = target or downloads()
            name = record['name']
            result = dest/name
            for i in range(101):
                try:
                    os.link(payload, result, follow_symlinks=False)
                    break
                except FileExistsError:
                    # Preserve the final extension, even with very long names.
                    result = dest/(str(i+1) + '-' + os.fsdecode(os.fsencode(name)[-245:]))
            else:
                raise ValueError('Free up a name in Downloads before keeping this file.')
        elif action != 'delete':
            raise ValueError('Unknown review action.')
        payload.unlink()
        (folder/'record').unlink()
        folder.rmdir()
        return result if action == 'keep' else None
    finally:
        os.close(fd)


def retry(key, token):
    """Requeue only the same, unmodified item the user reviewed."""
    folder = item_path(key)
    payload = folder/'payload'
    with os.fdopen(os.open(payload, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as stream:
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        info = os.fstat(stream.fileno())
        record = read(key)
        if (record['token'] != token or record['state'] not in RETRYABLE or
                not regular(info) or info.st_size > MAX_SIZE or
                identity(info) != record.get('identity') or identity(info) != identity(payload.lstat())):
            raise ValueError('This item cannot be rescanned. Refresh File Check.')
        record.update(state='waiting', token=secrets.token_hex(16))
        save(folder, record)


def scan(paths):
    """One isolated ClamAV process per small batch. Only fixed mount names reach its output."""
    if not available('downloads') or not definitions_ready():
        return ['database'] * len(paths)
    aliases = ['/sample' + str(i) for i in range(len(paths))]
    mounts = [arg for path, alias in zip(paths, aliases) for arg in ('--ro-bind', str(path), alias)]
    cmd = ['/usr/bin/bwrap', '--unshare-all', '--unshare-user', '--die-with-parent',
           '--new-session', '--clearenv', '--setenv', 'LANG', 'C', '--setenv', 'HOME', '/tmp',
           '--ro-bind', '/usr/lib', '/usr/lib', '--symlink', 'usr/lib', '/lib',
           '--symlink', 'usr/lib64', '/lib64', '--ro-bind', '/usr/lib64', '/usr/lib64',
           '--ro-bind', '/usr/bin/clamscan', '/clamscan',
           '--ro-bind', str(DATABASE), '/db', '--dev', '/dev', '--proc', '/proc',
           '--size', str(MAX_SIZE), '--tmpfs', '/tmp',
           *mounts, '--chdir', '/tmp',
           '/clamscan', '--database=/db', '--no-summary', '--alert-exceeds-max=yes',
           '--alert-encrypted=yes', f'--max-filesize={MAX_SIZE + 1}',
           f'--max-scansize={2 * MAX_SIZE}', '--max-scantime=300000', *aliases]
    try:
        proc = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=240)
    except (OSError, subprocess.TimeoutExpired):
        return ['error'] * len(paths)
    lines = proc.stdout.splitlines()
    results = []
    for alias in aliases:
        prefix = alias.encode() + b': '
        matches = [line[len(prefix):] for line in lines if line.startswith(prefix)]
        if any(line.endswith(b' FOUND') for line in matches):
            limited = all(line.startswith((b'Heuristics.Encrypted.', b'Heuristics.Limits.Exceeded'))
                          for line in matches)
            results.append('limited' if limited else 'flagged')
        elif (matches == [b'OK'] and proc.returncode in (0, 1) and not proc.stderr.strip()
              and len(lines) == len(aliases)):
            results.append('clear')
        else:
            results.append('error')
    if proc.returncode == 1 and not set(results).intersection(('flagged', 'limited')):
        return ['error'] * len(paths)
    return results


def check_batch(keys, target):
    work = []
    states = []
    for key in keys:
        try:
            record = read(key)
            if record['state'] != 'waiting':
                continue
            path = item_path(key)/'payload'
            st = path.lstat()
            if not regular(st) or identity(st) != record.get('identity'):
                states.append(finish(key, record, 'changed', target))
            elif st.st_size > MAX_SIZE:
                states.append(finish(key, record, 'large', target))
            else:
                work.append((key, record, path))
        except (OSError, ValueError, KeyError):
            states.append('error')
    # Give large downloads an independent timeout. Keep the single worker
    # and share the signature database load for small files.
    batches = [[entry] for entry in work if entry[1]['identity'][2] > 100 * MIB]
    small = [entry for entry in work if entry[1]['identity'][2] <= 100 * MIB]
    if small:
        batches.insert(0, small)
    for batch in batches:
        outcomes = scan([entry[2] for entry in batch])
        for (key, record, path), outcome in zip(batch, outcomes):
            try:
                states.append(finish(key, record, outcome, target))
            except (OSError, ValueError):
                states.append('error')
    return states


def finish(key, record, state, target):
    folder = item_path(key)
    payload = folder/'payload'
    token = record['token']
    current = identity(payload.lstat())
    if current != record.get('identity'):
        record['identity'] = current
        state = 'changed'
    if state == 'clear':
        try:
            decision(key, token, 'keep', target)
            return state
        except (OSError, ValueError):
            state = 'error'
    record.update(state=state, token=secrets.token_hex(16))
    save(folder, record)
    return state


def vault_mounted():
    """Check the actual local FUSE mount, including its source and owner."""
    if PLAIN.is_symlink() or not PLAIN.is_mount():
        return False
    def escaped(path):
        return (os.fsencode(path).replace(b'\\', b'\\134').replace(b' ', b'\\040')
                .replace(b'\n', b'\\012').replace(b'\t', b'\\011'))
    point = escaped(PLAIN)
    source = escaped(VAULT.resolve())
    owner = b'user_id=%d' % os.getuid()
    with open('/proc/self/mountinfo', 'rb') as stream:
        for line in stream:
            mount, _, device = line.partition(b' - ')
            fields = mount.split()
            if len(fields) < 6 or fields[4] != point:
                continue
            fs = device.split()
            return (len(fs) == 3 and fs[:2] == [b'fuse.gocryptfs', source]
                    and owner in fs[2].split(b',') and b'allow_other' not in fs[2].split(b',')
                    and {b'nodev', b'noexec', b'nosuid'}.issubset(fields[5].split(b',')))
    return False


def vault(action, phrase=''):
    """Use gocryptfs's standard encrypted format and a private, ephemeral mount."""
    if not available('vault'):
        raise ValueError('Install the Vault tools first.')
    if action == 'lock':
        if not PLAIN.is_mount():
            return
        if not vault_mounted():
            raise ValueError('Unexpected mount at the Vault folder. Nothing was unmounted.')
        cmd = ['/usr/bin/fusermount3', '-u', str(PLAIN)]
    else:
        if not phrase or any(c in phrase for c in '\r\n\0') or len(phrase.encode()) > 512:
            raise ValueError('Enter a single-line passphrase of up to 512 bytes.')
        if PLAIN.is_mount():
            raise ValueError('Vault is already unlocked.')
        if action == 'create':
            if len(phrase.strip()) < 12:
                raise ValueError('Use at least 12 characters for this separate vault passphrase.')
            private(VAULT)
            if any(VAULT.iterdir()):
                raise ValueError('Existing Vault data found. Nothing was replaced.')
            # Higher memory cost for new vaults. Never rewrite an existing key.
            cmd = ['/usr/bin/gocryptfs', '-q', '-init', '-scryptn', '18', str(VAULT)]
        elif action == 'unlock':
            if (VAULT/'gocryptfs.conf').is_symlink() or not (VAULT/'gocryptfs.conf').is_file():
                raise ValueError('Vault configuration missing. Restore your complete backup.')
            private(VAULT)
            private(PLAIN)
            if any(PLAIN.iterdir()):
                raise ValueError('The Vault mount folder is not empty. Move those unencrypted files to safety first.')
            cmd = ['/usr/bin/gocryptfs', '-q', '-idle', '15m', '-ko', 'noexec,nodev,nosuid',
                   str(VAULT), str(PLAIN)]
        else:
            raise ValueError('Unknown Vault action.')
    proc = subprocess.run(cmd, input=phrase.encode()+b'\n', timeout=60,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if proc.returncode or (action == 'lock' and PLAIN.is_mount()) or (action == 'unlock' and not vault_mounted()):
        if action == 'lock':
            raise ValueError('Close files and windows using Vault, then try locking it again.')
        if action == 'unlock' and not proc.returncode and PLAIN.is_mount():
            subprocess.run(['/usr/bin/fusermount3', '-u', str(PLAIN)], timeout=10, check=True)
        raise ValueError('Vault could not be opened. Check the passphrase and your FUSE installation.')
    if action == 'lock':
        try:
            PLAIN.rmdir()
        except OSError:
            pass  # Never remove anything a user may have saved outside the mount.
