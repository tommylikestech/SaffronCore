"""File Check. Watch direct children of Downloads only after the user opts in."""
import ctypes
import os
import struct
import sys
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from gi.repository import Gio, GLib

from file_protection import HOLD, check_batch, downloads, hold, items, private, regular, retry

CLOSE, MOVED_FROM, MOVED_TO, CREATE, DELETE = 8, 64, 128, 256, 512
GONE, OVERFLOW, ISDIR = 0x8c00, 0x4000, 0x40000000
EVENT = struct.Struct('iIII')
PARTIAL = ('.part', '.crdownload', '.download', '.partial', '.opdownload')


def watch(folder):
    libc = ctypes.CDLL(None, use_errno=True)
    fd = libc.inotify_init1(os.O_NONBLOCK | os.O_CLOEXEC)
    if fd < 0 or libc.inotify_add_watch(fd, os.fsencode(folder),
             CLOSE | CREATE | MOVED_TO | MOVED_FROM | DELETE | 0xc00 | 0x03000000) < 0:
        raise OSError(ctypes.get_errno(), 'Cannot watch Downloads')
    return fd


class Watcher(Gio.Application):
    def __init__(self):
        super().__init__(application_id='org.saffroncore.FileCheck')
        self.pending = deque()
        self.created = set()
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.running = False
        self.problem = False
        review = Gio.SimpleAction.new('review', None)
        review.connect('activate', self.review)
        self.add_action(review)
        rescan = Gio.SimpleAction.new('rescan', GLib.VariantType.new('(ss)'))
        rescan.connect('activate', self.rescan)
        self.add_action(rescan)
        self.connect('activate', self.start)

    def review(self, *_):
        # Home needs its own lifecycle. Stopping the watcher must not also
        # close Settings, its authentication agent or an unlocked Vault.
        Gio.Subprocess.new(['/usr/bin/systemd-run', '--user', '--collect',
                            '--property=ExitType=cgroup',
                            '/usr/bin/saffroncore-welcome', '--page', 'security'],
                           Gio.SubprocessFlags.NONE)

    def rescan(self, _action, value):
        if not hasattr(self, 'folder'):
            return
        key, token = value.unpack()
        try:
            retry(key, token)
        except (ValueError, OSError, KeyError):
            self.notice('The held file changed or is unavailable. Review it in Home.')
            return
        self.pending.append(key)
        self.next_item()
        (HOLD/'.status').touch()

    def start(self, *_):
        if hasattr(self, 'fd'):
            return
        try:
            private(HOLD)
            self.folder = downloads()
            self.fd = watch(self.folder)
        except (ValueError, OSError):
            self.notice('File Check could not watch Downloads. Review your setup in Home.')
            self.problem = True
            return
        self.hold()
        GLib.unix_fd_add_full(GLib.PRIORITY_DEFAULT, self.fd, GLib.IO_IN, self.events)
        for key, record in items():
            if record['state'] == 'waiting':
                self.pending.append(key)
        self.next_item()

    def notice(self, detail):
        notice = Gio.Notification.new('SaffronCore File Check')
        notice.set_body(detail)
        notice.set_icon(Gio.ThemedIcon.new('security-high-symbolic'))
        notice.add_button('Review in Security', 'app.review')
        notice.set_default_action('app.review')
        self.send_notification('review', notice)

    def events(self, fd, condition):
        data = os.read(fd, 65536)
        offset = 0
        while offset < len(data):
            _, flags, _, length = EVENT.unpack_from(data, offset)
            offset += EVENT.size
            name = os.fsdecode(data[offset:offset+length].split(b'\0', 1)[0])
            offset += length
            if flags & GONE:
                self.problem = True
                self.notice('Downloads moved or disappeared. Check File Check in Home.')
                self.quit()
                return False
            if flags & OVERFLOW:
                self.created.clear()
                self.notice('Some downloads may have been missed. Review Downloads before opening files.')
                continue
            if not name or flags & ISDIR:
                continue
            if flags & (DELETE | MOVED_FROM):
                self.created.discard(name)
                continue
            if flags & CREATE:
                if len(self.created) >= 8192:
                    self.created.clear()
                    self.notice('Many new files arrived. Check Downloads for missed files.')
                self.created.add(name)
                continue
            # Existing files edited after opt-in do not count as new downloads.
            if flags & MOVED_TO or flags & CLOSE and name in self.created:
                self.created.discard(name)
                if not name.lower().endswith(PARTIAL):
                    self.capture(name)
        self.next_item()
        return True

    def capture(self, name):
        path = self.folder/name
        try:
            st = path.lstat()
            if not regular(st) or not st.st_size:
                return
            self.pending.append(hold(path, st))
            (HOLD/'.status').touch()
        except FileNotFoundError:
            pass  # Temporary file already renamed.
        except (ValueError, OSError):
            self.notice('A new file could not be isolated. Check Downloads before opening it.')

    def next_item(self):
        if self.running or not self.pending:
            return
        self.running = True
        GLib.timeout_add(250, self.dispatch)

    def dispatch(self):
        keys = [self.pending.popleft() for _ in range(min(8, len(self.pending)))]
        job = self.worker.submit(check_batch, keys, self.folder)
        job.add_done_callback(lambda future: GLib.idle_add(self.finished, future))
        return False

    def finished(self, job):
        self.running = False
        try:
            states = job.result()
            (HOLD/'.status').touch()
        except Exception:
            states = ['error']
        if 'flagged' in states:
            self.notice('Possible malware detected. Click to review the isolated file in Security.')
        elif set(states) - {'clear'}:
            self.notice('A download needs review. Click to open File Check in Home → Security.')
        self.next_item()
        return False


if __name__ == '__main__':
    if os.getuid() == 0:
        sys.exit('File Check is a user service.')
    os.umask(0o077)
    app = Watcher()
    code = app.run()
    sys.exit(1 if app.problem else code)
