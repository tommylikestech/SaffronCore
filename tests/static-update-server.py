#!/usr/bin/env python3
"""Loopback-only HTTPS fixture for disposable QEMU guests, never production hosting."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import ssl

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('directory'); parser.add_argument('--cert', required=True); parser.add_argument('--key', required=True)
parser.add_argument('--port', type=int, default=8443)
args = parser.parse_args()
server = ThreadingHTTPServer(('127.0.0.1', args.port), partial(SimpleHTTPRequestHandler, directory=args.directory))
context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); context.load_cert_chain(args.cert, args.key)
server.socket = context.wrap_socket(server.socket, server_side=True)
server.serve_forever()
