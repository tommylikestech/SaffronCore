#!/usr/bin/env python3
"""Local QEMU test harness. All disks are new disposable qcow2 files."""
import argparse
import base64
import json
import os
import secrets
from pathlib import Path
import shutil
import socket
import subprocess
import time


def request(path, payload, qmp=False, timeout=30):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(timeout)
        client.connect(str(path))
        stream = client.makefile('rwb', buffering=0)
        if qmp:
            stream.readline()
            stream.write(b'{"execute":"qmp_capabilities"}\n')
            while 'return' not in json.loads(stream.readline()):
                pass
        else:
            # The guest-agent stream can retain partial replies across a reboot
            # or timeout. QGA requires a delimiter sync on each new connection.
            token = secrets.randbits(63)
            stream.write(b'\xff' + json.dumps({'execute': 'guest-sync-delimited', 'arguments': {'id': token}}).encode() + b'\n')
            while True:
                raw = stream.readline()
                if not raw:
                    raise RuntimeError('QEMU closed its control socket during guest sync')
                try:
                    reply = json.loads(raw.rsplit(b'\xff', 1)[-1])
                except (ValueError, UnicodeDecodeError):
                    continue
                if reply.get('return') == token:
                    break
        stream.write(json.dumps(payload).encode() + b'\n')
        while True:
            raw = stream.readline()
            if not raw:
                raise RuntimeError('QEMU closed its control socket')
            data = json.loads(raw)
            if 'error' in data:
                raise RuntimeError(data['error'])
            if 'return' in data:
                return data['return']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--state', type=Path, default=Path('/root/saffroncore-vm'))
    sub = parser.add_subparsers(dest='action', required=True)
    boot = sub.add_parser('boot')
    boot.add_argument('--iso', type=Path)
    boot.add_argument('--usb', action='store_true', help='Boot the ISO as a read-only raw USB image instead of a CD-ROM')
    boot.add_argument('--uefi', action='store_true')
    boot.add_argument('--secure-boot', action='store_true')
    boot.add_argument('--installed', action='store_true')
    boot.add_argument('--cpu', default='host')
    boot.add_argument('--audio', action='store_true', help='Add a virtual HDA device with silent host output for audio-control QA')
    boot.add_argument('--acpi-table', type=Path, help='Explicit QA-only ACPI table for this disposable QEMU guest')
    shot = sub.add_parser('screenshot')
    shot.add_argument('file', type=Path)
    execute = sub.add_parser('exec')
    execute.add_argument('command', nargs=argparse.REMAINDER)
    run_script = sub.add_parser('run-script')
    run_script.add_argument('script', type=Path)
    run_script.add_argument('script_args', nargs=argparse.REMAINDER)
    hmp = sub.add_parser('hmp')
    hmp.add_argument('command')
    click = sub.add_parser('click')
    click.add_argument('x', type=int)
    click.add_argument('y', type=int)
    click.add_argument('--width', type=int, default=1280)
    click.add_argument('--height', type=int, default=800)
    typing = sub.add_parser('type')
    typing.add_argument('text')
    fetch = sub.add_parser('fetch')
    fetch.add_argument('guest_path')
    fetch.add_argument('destination', type=Path)
    push = sub.add_parser('push')
    push.add_argument('source', type=Path)
    push.add_argument('guest_path')
    sub.add_parser('stop')
    args = parser.parse_args()
    state = args.state.resolve()
    state.mkdir(parents=True, exist_ok=True)
    qmp = state / 'qmp.sock'
    qga = state / 'qga.sock'
    if args.action == 'boot':
        disk = state / 'disk.qcow2'
        if not disk.exists():
            subprocess.run(['qemu-img', 'create', '-f', 'qcow2', str(disk), '40G'], check=True)
        for path in (qmp, qga):
            if path.exists():
                raise RuntimeError(f'Control socket already exists: {path}. Stop the existing VM first.')
        cmd = ['qemu-system-x86_64', '-name', 'SaffronCore QA', '-enable-kvm', '-cpu', args.cpu,
               '-m', '6144', '-smp', '4', '-display', 'none', '-vga', 'virtio',
               '-device', 'qemu-xhci', '-device', 'usb-tablet',
               '-drive', f'file={disk},format=qcow2,if=virtio',
               '-device', 'virtio-serial', '-chardev', f'socket,path={qga},server=on,wait=off,id=qga0',
               '-device', 'virtserialport,chardev=qga0,name=org.qemu.guest_agent.0',
               '-qmp', f'unix:{qmp},server=on,wait=off',
               '-netdev', 'user,id=net0', '-device', 'virtio-net-pci,netdev=net0,id=nic0',
               '-serial', f'file:{state}/serial.log', '-daemonize', '-pidfile', str(state / 'pid')]
        if args.audio:
            # A fixed free slot preserves the installed disk's PCI boot path.
            cmd.extend(['-audiodev','none,id=qa-audio','-device','intel-hda,addr=0x1b','-device','hda-duplex,audiodev=qa-audio'])
        if args.acpi_table:
            table = args.acpi_table.resolve(strict=True)
            if not table.is_file():
                parser.error('--acpi-table must be a compiled SSDT test fixture')
            with table.open('rb') as stream:
                signature = stream.read(4)
            if signature != b'SSDT':
                parser.error('--acpi-table must be a compiled SSDT test fixture')
            cmd.extend(['-acpitable', 'file='+str(table).replace(',', ',,')])
        if not args.installed:
            if not args.iso:
                parser.error('--iso is required for live boot')
            if args.usb:
                cmd.extend(['-drive', f'file={args.iso.resolve()},format=raw,if=none,readonly=on,id=liveusb',
                            '-device', 'usb-storage,drive=liveusb,bootindex=1'])
            else:
                cmd.extend(['-cdrom', str(args.iso.resolve()), '-boot', 'd'])
        if args.uefi:
            variables = state / ('OVMF_VARS.ms.fd' if args.secure_boot else 'OVMF_VARS.fd')
            if not variables.exists():
                shutil.copy('/usr/share/OVMF/OVMF_VARS_4M.ms.fd' if args.secure_boot else '/usr/share/OVMF/OVMF_VARS_4M.fd', variables)
            firmware = '/usr/share/OVMF/OVMF_CODE_4M.secboot.fd' if args.secure_boot else '/usr/share/OVMF/OVMF_CODE_4M.fd'
            if args.secure_boot:
                cmd.extend(['-machine', 'q35,smm=on', '-global', 'driver=cfi.pflash01,property=secure,value=on'])
            cmd.extend(['-drive', f'if=pflash,format=raw,readonly=on,file={firmware}',
                        '-drive', f'if=pflash,format=raw,file={variables}'])
        elif args.secure_boot:
            parser.error('--secure-boot requires --uefi')
        subprocess.run(cmd, check=True)
        print(f'VM running with disposable disk: {disk}')
    elif args.action == 'screenshot':
        args.file.parent.mkdir(parents=True, exist_ok=True)
        request(qmp, {'execute': 'screendump', 'arguments': {'filename': str(args.file.resolve()), 'format': 'png'}}, qmp=True)
        print(args.file)
    elif args.action == 'click':
        # A new login resets the compositor's pointer, but QEMU's tablet can
        # retain its last absolute coordinates. Repeating that exact target can
        # then produce no motion event. Send a nearby position before the target
        # so the click is resolved at the requested surface after session changes.
        target_x = round(args.x * 32767 / args.width)
        request(qmp, {'execute': 'input-send-event', 'arguments': {'events': [
            {'type': 'abs', 'data': {'axis': 'x', 'value': max(0, target_x - 64) if target_x else 64}},
            {'type': 'abs', 'data': {'axis': 'y', 'value': round(args.y * 32767 / args.height)}},
        ]}}, qmp=True)
        time.sleep(.03)
        events = [
            {'type': 'abs', 'data': {'axis': 'x', 'value': target_x}},
            {'type': 'abs', 'data': {'axis': 'y', 'value': round(args.y * 32767 / args.height)}},
        ]
        request(qmp, {'execute': 'input-send-event', 'arguments': {'events': events}}, qmp=True)
        # Let the compositor resolve pointer focus before pressing. Combining a
        # teleport and click in one input frame can target the previous surface.
        time.sleep(.08)
        request(qmp, {'execute': 'input-send-event', 'arguments': {'events': [{'type': 'btn', 'data': {'down': True, 'button': 'left'}}]}}, qmp=True)
        time.sleep(.06)
        request(qmp, {'execute': 'input-send-event', 'arguments': {'events': [{'type': 'btn', 'data': {'down': False, 'button': 'left'}}]}}, qmp=True)
    elif args.action == 'hmp':
        print(request(qmp, {'execute': 'human-monitor-command', 'arguments': {'command-line': args.command}}, qmp=True))
    elif args.action == 'type':
        punctuation = {' ': 'spc', '-': 'minus', '_': 'shift-minus', '.': 'dot', '!': 'shift-1', '@': 'shift-2', '/': 'slash', ',': 'comma'}
        for char in args.text:
            if char.isascii() and char.isalnum():
                key = ('shift-' + char.lower()) if char.isupper() else char
            elif char in punctuation:
                key = punctuation[char]
            else:
                raise ValueError(f'Unsupported test keyboard character: {char!r}')
            request(qmp, {'execute': 'human-monitor-command', 'arguments': {'command-line': f'sendkey {key} 10'}}, qmp=True)
            time.sleep(0.025)
    elif args.action == 'stop':
        request(qmp, {'execute': 'quit'}, qmp=True)
    elif args.action == 'push':
        handle = request(qga, {'execute': 'guest-file-open', 'arguments': {'path': args.guest_path, 'mode': 'w'}})
        try:
            with args.source.open('rb') as source:
                while chunk := source.read(65536):
                    result = request(qga, {'execute': 'guest-file-write', 'arguments': {'handle': handle, 'buf-b64': base64.b64encode(chunk).decode()}})
                    if result.get('count') != len(chunk):
                        raise RuntimeError('Short guest file write')
        finally:
            request(qga, {'execute': 'guest-file-close', 'arguments': {'handle': handle}})
        print(args.guest_path)
    elif args.action == 'fetch':
        handle = request(qga, {'execute': 'guest-file-open', 'arguments': {'path': args.guest_path, 'mode': 'r'}})
        args.destination.parent.mkdir(parents=True, exist_ok=True)
        try:
            with args.destination.open('wb') as output:
                while True:
                    data = request(qga, {'execute': 'guest-file-read', 'arguments': {'handle': handle, 'count': 65536}})
                    output.write(base64.b64decode(data.get('buf-b64', '')))
                    if data.get('eof'):
                        break
        finally:
            request(qga, {'execute': 'guest-file-close', 'arguments': {'handle': handle}})
        print(args.destination)
    elif args.action in ('exec', 'run-script'):
        cmd = ['/bin/bash', '-c', args.script.read_text(), 'saffroncore-test', *args.script_args] if args.action == 'run-script' else args.command
        if cmd and cmd[0] == '--':
            cmd = cmd[1:]
        if not cmd:
            parser.error('Supply a guest command')
        launched = request(qga, {'execute': 'guest-exec', 'arguments': {'path': cmd[0], 'arg': cmd[1:], 'capture-output': True}})
        deadline = time.monotonic() + 50
        while time.monotonic() < deadline:
            result = request(qga, {'execute': 'guest-exec-status', 'arguments': {'pid': launched['pid']}})
            if result.get('exited'):
                for field in ('out-data', 'err-data'):
                    if field in result:
                        print(base64.b64decode(result[field]).decode(errors='replace'), end='')
                raise SystemExit(result.get('exitcode', 1))
            time.sleep(0.3)
        raise TimeoutError('Guest command is still running after 50 seconds')


if __name__ == '__main__':
    main()
