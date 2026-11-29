#!/usr/bin/python3
"""Keep user data intact across the explicit legacy-name transition."""
import os
from pathlib import Path
import sys
import tempfile

with tempfile.TemporaryDirectory(prefix='saffroncore-rename-test-') as folder:
    for key, name in [('XDG_DATA_HOME', 'data'), ('XDG_CONFIG_HOME', 'config'), ('XDG_STATE_HOME', 'state')]:
        os.environ[key] = str(Path(folder) / name)
    os.environ['GSETTINGS_BACKEND'] = 'memory'
    sys.path.insert(0, '/usr/share/saffroncore')
    from migration import move_data, migrate
    from gi.repository import Gio
    old_notes = Path(folder) / 'data/saffron/notes.json'
    old_notes.parent.mkdir(parents=True)
    old_notes.write_text('my original notes')
    old_config = Path(folder) / 'config/saffron-updates/settings.json'
    old_config.parent.mkdir(parents=True)
    old_config.write_text('{damaged preferences')
    move_data()
    new_notes = Path(folder) / 'data/saffroncore/notes.json'
    assert new_notes.read_text() == 'my original notes'
    assert (Path(folder) / 'config/saffroncore-updates/settings.json').read_text() == '{damaged preferences'
    old_notes.parent.mkdir()
    old_notes.write_text('separate old copy')
    move_data()
    assert old_notes.read_text() == 'separate old copy' and new_notes.read_text() == 'my original notes'
    shell = Gio.Settings.new('org.gnome.shell')
    shell.set_strv('enabled-extensions', ['unrelated.extension', 'saffron@saffron.local'])
    shell.set_strv('favorite-apps', ['org.saffron.Notes.desktop', 'my.app.desktop'])
    migrate()
    assert shell.get_strv('enabled-extensions') == ['unrelated.extension', 'saffroncore@saffroncore.local']
    assert shell.get_strv('favorite-apps') == ['org.saffroncore.Notes.desktop', 'my.app.desktop']
    migrate()
    assert new_notes.read_text() == 'my original notes'
    print('PASS: damaged preferences cannot block migration; notes, conflicting copies and unrelated settings survive')
