#!/usr/bin/python3
"""Real GIO Exec expansion and immutable-entry checks in a disposable VM."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import time
from gi.repository import Gio

assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
sys.path.insert(0, '/usr/share/saffroncore/native')
from app_info import launch

with tempfile.TemporaryDirectory(prefix='native launch ') as folder:
    base = Path(folder)
    script = base/'capture arguments.py'
    script.write_text('import json,sys\nfrom pathlib import Path\n'
                      'Path(sys.argv[1]).write_text(json.dumps(sys.argv[2:]))\n')
    output = base/'arguments.json'
    entry = base/'org.saffroncore.LaunchQA.desktop'
    contents = ('[Desktop Entry]\nType=Application\nName=Launch QA\n'
                'X-Flatpak=org.saffroncore.LaunchQA\nDBusActivatable=true\n'
                f'Exec=/usr/bin/python3 "{script}" "{output}" "two words" literal\n')
    entry.write_text(contents)
    digest = hashlib.sha256(entry.read_bytes()).hexdigest()
    app = Gio.DesktopAppInfo.new_from_filename(str(entry))
    assert app.get_boolean('DBusActivatable')
    assert launch(app, None)
    deadline = time.monotonic()+5
    while not output.exists() and time.monotonic()<deadline:
        time.sleep(.05)
    assert json.loads(output.read_text()) == ['two words', 'literal']
    assert hashlib.sha256(entry.read_bytes()).hexdigest() == digest
    assert app.get_boolean('DBusActivatable')
    entry.write_text(contents+'#'+'x'*(1024*1024)+'\n')
    app = Gio.DesktopAppInfo.new_from_filename(str(entry))
    try:
        launch(app, None)
    except ValueError as error:
        assert '1 MiB' in str(error)
    else:
        raise AssertionError('Oversized Flatpak desktop entry accepted')
print('PASS: real GIO preserves quoted arguments and paths with spaces; source entry and original app stay unchanged; oversized entry rejected')
