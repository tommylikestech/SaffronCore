#!/usr/bin/python3
"""Run inside the image: reject invalid schema IDs, keys, types and enums."""
import configparser
import os
from pathlib import Path
os.environ['GSETTINGS_BACKEND'] = 'memory'
from gi.repository import Gio, GLib

config = configparser.ConfigParser(interpolation=None)
config.read(sorted(str(path) for path in Path('/etc/dconf/db/saffroncore.d').glob('*') if path.is_file()))
source = Gio.SettingsSchemaSource.get_default()
blur = Path('/usr/share/gnome-shell/extensions/blur-my-shell@aunetx/schemas')
if blur.is_dir():
    source = Gio.SettingsSchemaSource.new_from_directory(str(blur), source, False)
errors = []
count = 0
for group in config.sections():
    schema_id = group.replace('/', '.')
    if group.startswith('org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/'):
        schema_id = 'org.gnome.settings-daemon.plugins.media-keys.custom-keybinding'
    schema = source.lookup(schema_id, True)
    if schema is None:
        errors.append(f'Unknown schema: {schema_id}')
        continue
    for key, raw in config[group].items():
        if not schema.has_key(key):
            errors.append(f'Unknown key: {schema_id}:{key}')
            continue
        schema_key = schema.get_key(key)
        try:
            value = GLib.Variant.parse(schema_key.get_value_type(), raw, None, None)
            if not schema_key.range_check(value):
                errors.append(f'Invalid range: {schema_id}:{key}={raw}')
        except GLib.Error as error:
            errors.append(f'Invalid type: {schema_id}:{key}: {error}')
        count += 1
for error in errors:
    print('FAIL:', error)
print(f'Validated {count} desktop defaults; {len(errors)} errors')
raise SystemExit(bool(errors))
