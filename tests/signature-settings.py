#!/usr/bin/python3
"""Exercise first-login migration without touching the user's dconf database."""
import os
from pathlib import Path
import runpy
import sys
import tempfile

with tempfile.TemporaryDirectory(prefix='saffroncore-settings-test-') as folder:
    os.environ['GSETTINGS_BACKEND'] = 'memory'
    os.environ['XDG_STATE_HOME'] = folder
    from gi.repository import Gio
    background = Gio.Settings.new('org.gnome.desktop.background')
    interface = Gio.Settings.new('org.gnome.desktop.interface')
    shell = Gio.Settings.new('org.gnome.shell')
    background.set_string('picture-uri', 'file:///home/test/my-wallpaper.png')
    background.set_string('picture-uri-dark', 'file:///home/test/my-night.png')
    interface.set_string('icon-theme', 'MyIcons')
    shell.set_strv('favorite-apps', ['my.application.desktop'])
    shell.set_strv('enabled-extensions', ['my.extension', 'dash-to-dock@micxgx.gmail.com', 'saffroncore@saffroncore.local'])
    sys.argv = ['session.py']
    runpy.run_path('/usr/share/saffroncore/session.py', run_name='__main__')
    assert background.get_string('picture-uri') == 'file:///home/test/my-wallpaper.png'
    assert background.get_string('picture-uri-dark') == 'file:///home/test/my-night.png'
    assert interface.get_string('icon-theme') == 'MyIcons'
    assert shell.get_strv('favorite-apps') == ['my.application.desktop']
    assert shell.get_strv('enabled-extensions') == ['my.extension', 'saffroncore@saffroncore.local']
    assert (Path(folder) / 'saffroncore/signature-desktop.json').is_file()
    print('PASS: custom wallpaper, icons, favorites and unrelated extensions are preserved')
    try:
        runpy.run_path('/usr/share/saffroncore/session.py', run_name='__main__')
    except SystemExit as error:
        assert error.code == 0
    assert interface.get_string('icon-theme') == 'MyIcons'
    sys.argv = ['session.py', '--apply']
    runpy.run_path('/usr/share/saffroncore/session.py', run_name='__main__')
    assert interface.get_string('icon-theme') == 'SaffronCore'
    assert background.get_string('picture-uri').endswith('/orbit.svg')
    assert 'org.saffroncore.Notes.desktop' in shell.get_strv('favorite-apps')
    print('PASS: migration is one-time; explicitly applying the look restores SaffronCore defaults')
