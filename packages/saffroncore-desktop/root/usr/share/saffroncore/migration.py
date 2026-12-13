"""Explicit legacy-name compatibility for a one-time, per-user rename."""
import json
import os
from pathlib import Path
import subprocess
from gi.repository import Gio, GLib
from desktop_settings import pinned_settings


def move_data():
    for base, old_name, new_name in [
        (GLib.get_user_data_dir(), 'saffron', 'saffroncore'),
        (GLib.get_user_state_dir(), 'saffron', 'saffroncore'),
        (GLib.get_user_config_dir(), 'saffron-updates', 'saffroncore-updates'),
    ]:
        old, new = Path(base) / old_name, Path(base) / new_name
        if old.is_dir() and not old.is_symlink() and not new.exists():
            try:
                old.rename(new)
            except (FileNotFoundError, FileExistsError):
                if not new.is_dir():
                    raise
    settings = Path(GLib.get_user_config_dir()) / 'saffroncore-updates/settings.json'
    if settings.is_file():
        try:
            data = json.loads(settings.read_text())
        except (OSError, ValueError):
            return  # Preserve a damaged updater preference file; Notes still opens.
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, str):
                    data[key] = value.replace('raw.githubusercontent.com/tommylikestech/saffron/', 'raw.githubusercontent.com/tommylikestech/SaffronCore/')
            settings.write_text(json.dumps(data) + '\n')


def migrate():
    move_data()
    marker = Path(GLib.get_user_state_dir()) / 'saffroncore/name-migrated.json'
    if marker.exists():
        return
    schema = Gio.SettingsSchemaSource.get_default().lookup('org.gnome.shell', True)
    old_uuid, new_uuid = 'saffron@saffron.local', 'saffroncore@saffroncore.local'
    if schema:
        shell = Gio.Settings.new_full(schema, None, None)
        for key in ('enabled-extensions', 'disabled-extensions'):
            shell.set_strv(key, list(dict.fromkeys(new_uuid if item == old_uuid else item for item in shell.get_strv(key))))
    pins = pinned_settings()
    pins.set_strv('favorite-apps', [item.replace('org.saffron.', 'org.saffroncore.') for item in pins.get_strv('favorite-apps')])
    interface = Gio.Settings.new('org.gnome.desktop.interface')
    if interface.get_string('icon-theme') == 'Saffron':
        interface.set_string('icon-theme', 'SaffronCore')
    for schema in ('org.gnome.desktop.background', 'org.gnome.desktop.screensaver'):
        settings = Gio.Settings.new(schema)
        for key in settings.list_keys():
            if key in ('picture-uri', 'picture-uri-dark'):
                value = settings.get_string(key)
                if value.startswith('file:///usr/share/backgrounds/saffron/'):
                    settings.set_string(key, value.replace('/saffron/', '/saffroncore/'))
    # Dconf can read the old schema path even after its package has been removed.
    if os.environ.get('GSETTINGS_BACKEND') != 'memory':
        old = subprocess.run(['dconf', 'dump', '/org/gnome/shell/extensions/saffron/'], capture_output=True, text=True, check=True)
        if old.stdout.strip():
            subprocess.run(['dconf', 'load', '/org/gnome/shell/extensions/saffroncore/'], input=old.stdout, text=True, check=True)
    Gio.Settings.sync()
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(json.dumps({'version': 1}) + '\n')
    marker.chmod(0o600)
