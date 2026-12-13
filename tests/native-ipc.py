#!/usr/bin/python3
"""Exercise real socket framing boundaries without a running compositor."""
import json
from pathlib import Path
import socket
import struct
import sys
import threading
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'packages/saffroncore-native-session/root/usr/share/saffroncore/native'))
from ipc import receive, frame, LIMIT

class Framing(unittest.TestCase):
    def receive_chunks(self, chunks):
        reader, writer = socket.socketpair()
        reader.settimeout(1)
        def send():
            with writer:
                for chunk in chunks:
                    try:
                        writer.sendall(chunk)
                    except BrokenPipeError:
                        return
        worker = threading.Thread(target=send)
        worker.start()
        try:
            with reader:
                return receive(reader)
        finally:
            worker.join(2)
            self.assertFalse(worker.is_alive())

    def test_fragmented_header_and_unicode_payload(self):
        value = {'title':'Notes — café','views':[1,2,3]}
        data = json.dumps(value,ensure_ascii=False).encode()
        wire = struct.pack('<I',len(data))+data
        self.assertEqual(self.receive_chunks([bytes([b]) for b in wire]),value)

    def test_truncated_frame_disconnects(self):
        with self.assertRaises(ConnectionError):
            self.receive_chunks([struct.pack('<I',100),b'{}'])

    def test_oversize_and_empty_rejected_before_payload(self):
        for length in (0,LIMIT+1,2**32-1):
            with self.subTest(length=length), self.assertRaises(ValueError):
                self.receive_chunks([struct.pack('<I',length)])

    def test_malformed_json_rejected(self):
        with self.assertRaises(ValueError):
            self.receive_chunks([struct.pack('<I',4),b'nope'])

    def test_request_size_is_bounded(self):
        with self.assertRaises(ValueError):
            frame('test',{'value':'x'*LIMIT})

if __name__ == '__main__':
    unittest.main()
