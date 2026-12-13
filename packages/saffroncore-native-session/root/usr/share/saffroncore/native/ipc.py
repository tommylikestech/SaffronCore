"""Small bounded Wayfire 0.9 IPC adapter; no polling or UI-thread requests.

Wire format and method names: Wayfire v0.9.0 plugins/ipc and plugins/ipc-rules.
Original SaffronCore implementation, GPL-3.0-or-later, 2026.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import logging
import os
import socket
import struct
from gi.repository import GLib

LIMIT = 1024 * 1024

def frame(method, data=None):
    payload = json.dumps({'method': method, 'data': data or {}}).encode()
    if len(payload) > LIMIT - 4:
        raise ValueError('IPC request too large')
    return struct.pack('<I', len(payload)) + payload

def receive(client):
    def exact(size):
        chunks = bytearray()
        while len(chunks) < size:
            part = client.recv(size - len(chunks))
            if not part:
                raise ConnectionError('Compositor disconnected')
            chunks.extend(part)
        return chunks
    size, = struct.unpack('<I', exact(4))
    if not 0 < size <= LIMIT:
        raise ValueError('Invalid IPC response length')
    return json.loads(exact(size))

def request(method, data=None):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(2)
        client.connect(os.environ['WAYFIRE_SOCKET'])
        client.sendall(frame(method, data))
        answer = receive(client)
        if isinstance(answer, dict) and 'error' in answer:
            raise RuntimeError(answer['error'])
        return answer

class Compositor:
    def __init__(self, changed, disconnected):
        self.changed = changed
        self.disconnected = disconnected
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='native-ipc')
        self.pending = 0
        self.closed = False
        self.buffer = bytearray()
        self.events = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.events.settimeout(2)
        self.events.connect(os.environ['WAYFIRE_SOCKET'])
        self.events.sendall(frame('window-rules/events/watch', {'events': [
            'view-mapped', 'view-unmapped', 'view-focused', 'view-title-changed',
            'view-app-id-changed', 'view-minimized', 'wset-workspace-changed']}))
        receive(self.events)
        self.events.setblocking(False)
        self.watch = GLib.io_add_watch(self.events.fileno(),
            GLib.IO_IN | GLib.IO_HUP | GLib.IO_ERR, self._read)

    def _read(self, _fd, condition):
        if condition & (GLib.IO_HUP | GLib.IO_ERR):
            self.watch = 0
            self.disconnected()
            return False
        try:
            part = self.events.recv(65536)
            if not part:
                raise ConnectionError('Compositor disconnected')
            self.buffer.extend(part)
            if len(self.buffer) > LIMIT + 4:
                raise ValueError('IPC event buffer limit')
            updated = False
            while len(self.buffer) >= 4:
                size, = struct.unpack('<I', self.buffer[:4])
                if not 0 < size <= LIMIT:
                    raise ValueError('Invalid IPC event length')
                if len(self.buffer) < size + 4:
                    break
                message = json.loads(self.buffer[4:4+size])
                del self.buffer[:4+size]
                updated |= 'event' in message
            if updated:
                self.changed()
        except BlockingIOError:
            pass
        except (OSError, ValueError):
            self.watch = 0
            self.disconnected()
            return False
        return True

    def call(self, method, data=None, done=None, failed=None):
        if self.closed or self.pending >= 8:
            return False
        self.pending += 1
        future = self.pool.submit(request, method, data)
        def finished(result):
            def deliver():
                self.pending -= 1
                if self.closed:
                    return False
                try:
                    value = result.result()
                except Exception:
                    if failed:
                        logging.warning('Native compositor request unavailable: %s', method)
                        failed()
                    else:
                        logging.exception('Native compositor request failed: %s', method)
                else:
                    if done:
                        done(value)
                return False
            GLib.idle_add(deliver)
        future.add_done_callback(finished)
        return True

    def close(self):
        self.closed = True
        if self.watch:
            GLib.source_remove(self.watch)
        self.events.close()
        self.pool.shutdown(wait=False, cancel_futures=True)
