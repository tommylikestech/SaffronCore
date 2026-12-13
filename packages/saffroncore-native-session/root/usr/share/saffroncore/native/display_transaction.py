#!/usr/bin/python3
"""A short-lived preview guardian; Home exiting triggers rollback, not a save."""
import fcntl
import json
import os
from pathlib import Path
import selectors
import signal
import socket
import stat
import sys
import time
from displays import apply, digest, identity, matches, rollback, save, snapshot, validate
from ipc import frame, receive

SECONDS = 20


class Channel:
    def __init__(self):
        self.buffer = bytearray()
        self.selector = selectors.DefaultSelector()
        self.selector.register(sys.stdin.fileno(), selectors.EVENT_READ)

    def line(self, seconds):
        deadline = time.monotonic()+seconds
        while b'\n' not in self.buffer:
            if len(self.buffer) > 65536:
                raise ValueError('Display request is too large')
            remaining = deadline-time.monotonic()
            if remaining <= 0 or not self.selector.select(remaining):
                return None
            data = os.read(sys.stdin.fileno(), 4096)
            if not data:
                return None
            self.buffer.extend(data)
        result, _, rest = self.buffer.partition(b'\n')
        self.buffer = bytearray(rest)
        if len(result) > 65536:
            raise ValueError('Display request is too large')
        return result.decode('utf-8')


def emit(phase, **details):
    try:
        print(json.dumps({'phase': phase, **details}), flush=True)
    except BrokenPipeError:
        pass


def unlocked(runtime):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(2)
        client.connect(str(runtime/'wayfire.sock'))
        client.sendall(frame('saffroncore/session-state'))
        state = receive(client)
    if not isinstance(state, dict) or state.get('locked') is not False:
        raise RuntimeError('Unlock the desktop before changing displays')


def main():
    runtime = Path(os.environ['XDG_RUNTIME_DIR'])/'saffroncore-native'
    info = runtime.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise RuntimeError('The native session directory is unavailable')
    fd = os.open(runtime/'display-preview.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        raise RuntimeError('Another display preview is already open') from None
    channel = Channel()
    before = None
    active = False
    def interrupted(*_):
        # selectors catches InterruptedError as a retryable syscall interruption.
        # A deliberate termination must instead reach the rollback finally block.
        raise RuntimeError('Display preview was interrupted')
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGINT, interrupted)
    try:
        request = channel.line(5)
        if request is None:
            return
        request = json.loads(request)
        unlocked(runtime)
        before = snapshot()
        if request['baseline'] != digest(before):
            raise ValueError('Display settings changed. Refresh and try again.')
        desired = validate(before, request['outputs'])
        apply(desired, dryrun=True)
        active = True
        apply(desired)
        if not matches(snapshot(), desired):
            raise RuntimeError('The compositor did not apply the requested display settings')
        emit('preview', seconds=SECONDS)
        response = channel.line(SECONDS)
        if response == 'keep':
            unlocked(runtime)
            current = snapshot()
            if identity(current) != identity(before) or not matches(current, desired):
                raise ValueError('The display configuration changed during preview; settings were not saved')
            save(current, desired)
            active = False
            emit('kept')
        else:
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
            signal.signal(signal.SIGINT, signal.SIG_IGN)
            active = False
            rollback(before)
            emit('reverted', reason='timeout' if response is None else 'cancelled')
    finally:
        if active:
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
            signal.signal(signal.SIGINT, signal.SIG_IGN)
            rollback(before)
            emit('reverted', reason='interrupted')
        channel.selector.close()
        os.close(fd)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        emit('error', message=str(error)[:500])
        sys.exit(1)
