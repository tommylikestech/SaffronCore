#!/usr/bin/python3
"""Exercise real network filtering and policy preservation in a QA guest."""
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.request

assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
assert os.geteuid() == 0

def run(*args, **kwargs):
    return subprocess.run(args, check=True, text=True, capture_output=True, **kwargs)

state = Path('/var/lib/saffroncore/security/firewall-default.json')
original = state.read_bytes()
server = None
try:
    run('nft', '--check', '--file', '/etc/saffroncore/firewall.nft')
    run('systemctl', 'reload', 'saffroncore-firewall')
    run('systemctl', 'reload', 'saffroncore-firewall')
    run('nft', 'add', 'table', 'inet', 'saffroncore_qa_preserved')
    run('ip', 'netns', 'add', 'saffroncore-qa')
    run('ip', 'link', 'add', 'sf-qa-host', 'type', 'veth', 'peer', 'name', 'sf-qa-peer')
    run('ip', 'link', 'set', 'sf-qa-peer', 'netns', 'saffroncore-qa')
    run('ip', 'addr', 'add', '192.0.2.1/30', 'dev', 'sf-qa-host')
    run('ip', 'link', 'set', 'sf-qa-host', 'up')
    run('ip', 'netns', 'exec', 'saffroncore-qa', 'ip', 'addr', 'add', '192.0.2.2/30', 'dev', 'sf-qa-peer')
    run('ip', 'netns', 'exec', 'saffroncore-qa', 'ip', 'link', 'set', 'sf-qa-peer', 'up')
    server = subprocess.Popen(['python3', '-m', 'http.server', '45879', '--bind', '0.0.0.0'], cwd='/var/empty' if Path('/var/empty').exists() else '/tmp', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(.5)
    connect = ['ip', 'netns', 'exec', 'saffroncore-qa', 'python3', '-c', 'import socket; socket.create_connection(("192.0.2.1",45879),timeout=2).close()']
    assert subprocess.run(connect, capture_output=True).returncode != 0
    with urllib.request.urlopen('https://deb.debian.org/debian/README', timeout=20) as response:
        assert response.status == 200
    print('PASS: unsolicited inbound connection blocked; outgoing DNS/HTTPS and replies work')
    run('systemctl', 'stop', 'saffroncore-firewall')
    run(*connect)
    run('nft', 'list', 'table', 'inet', 'saffroncore_qa_preserved')
    state.unlink()
    run('/usr/libexec/saffroncore-security-init')
    assert json.loads(state.read_text())['initial_default'] == 'existing-policy'
    run('nft', 'delete', 'table', 'inet', 'saffroncore_qa_preserved')
    state.unlink()
    run('/usr/libexec/saffroncore-security-init')
    assert json.loads(state.read_text())['initial_default'] == 'existing-services'
    print('PASS: disabling removes only own table; existing firewall and listening server preserved')
finally:
    if server:
        server.terminate()
        server.wait(timeout=5)
    subprocess.run(['ip', 'link', 'delete', 'sf-qa-host'], capture_output=True)
    subprocess.run(['ip', 'netns', 'delete', 'saffroncore-qa'], capture_output=True)
    subprocess.run(['nft', 'delete', 'table', 'inet', 'saffroncore_qa_preserved'], capture_output=True)
    state.write_bytes(original)
    run('systemctl', 'start', 'saffroncore-firewall')
