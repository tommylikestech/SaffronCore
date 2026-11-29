#!/usr/bin/python3
"""Storage failure and corrupt-file checks, with an isolated data directory."""
import json
import os
from pathlib import Path
import sys
import tempfile

with tempfile.TemporaryDirectory(prefix='saffroncore-notes-test-') as folder:
    os.environ['XDG_DATA_HOME'] = folder
    sys.path.insert(0, '/usr/share/saffroncore')
    from notes import Notes
    class Sink:
        def set_text(self, _text): pass
        def add_toast(self, _toast): pass
    app = Notes()
    app.status = Sink()
    app.toast = Sink()
    app.refresh_notes = lambda: None
    app.data = {'notes': [{'id': 'test', 'text': 'A thought\n第二行'}], 'tasks': [{'text': 'One task', 'done': True}]}
    app.save()
    original = app.path.read_bytes()
    assert json.loads(original) == app.data
    assert app.path.stat().st_mode & 0o777 == 0o600
    assert not app.save_error
    print('PASS: Unicode notes/checklists persist atomically with private file permissions')
    original_path = app.path
    blocked = Path(folder) / 'not-a-directory'
    blocked.write_text('Keep me')
    app.path = blocked / 'notes.json'
    assert app.close() is True, 'Unsaved window was allowed to close'
    assert app.save_error and original_path.read_bytes() == original
    assert blocked.read_text() == 'Keep me'
    print('PASS: write failure preserves existing data and prevents closing unsaved work')
    original_path.write_text('{broken data')
    damaged = original_path.read_bytes()
    another = Notes()
    assert another.load_error
    another.save()
    assert original_path.read_bytes() == damaged
    print('PASS: malformed storage is never silently replaced')
