#!/usr/bin/python3
"""One-time user-session migration to the Version 1 signature desktop."""
import json
import sys
from pathlib import Path
from gi.repository import Gio, GLib
sys.path.insert(0, str(Path(__file__).resolve().parent))
from migration import migrate
migrate()

# Replace the store's local-file handler once, respecting other user choices.
handler_state = Path(GLib.get_user_state_dir()) / 'saffroncore' / 'deb-handler-1.4'
if not handler_state.exists():
    installer = Gio.DesktopAppInfo.new('org.saffroncore.PackageInstaller.desktop')
    if installer:
        for mime in ('application/vnd.debian.binary-package', 'application/x-deb'):
            current = Gio.AppInfo.get_default_for_type(mime, False)
            if current is None or current.get_id() in ('org.gnome.Software.desktop', 'org.gnome.Software.LocalFile.desktop', 'gnome-software-local-file-packagekit.desktop', 'gnome-software-local-file.desktop', 'org.gnome.FileRoller.desktop'):
                installer.set_as_default_for_type(mime)
        handler_state.parent.mkdir(parents=True, exist_ok=True)
        handler_state.touch(mode=0o600)

# Add Home once during this release migration, retaining the user's order.
# An explicit unpin after migration is respected on subsequent logins.
pin_state = Path(GLib.get_user_state_dir()) / 'saffroncore' / 'home-pin-1.3'
if not pin_state.exists():
    pin_settings = Gio.Settings.new('org.gnome.shell')
    pinned = pin_settings.get_strv('favorite-apps')
    if 'org.saffroncore.Welcome.desktop' not in pinned:
        pin_settings.set_strv('favorite-apps', pinned + ['org.saffroncore.Welcome.desktop'])
    Gio.Settings.sync()
    pin_state.parent.mkdir(parents=True, exist_ok=True)
    pin_state.touch(mode=0o600)

# Merge the former Settings favorite into Home once, preserving the position
# of an existing Home pin and the order of every unrelated favorite.
settings_state = Path(GLib.get_user_state_dir()) / 'saffroncore' / 'settings-home-2.0'
if not settings_state.exists():
    pin_settings = Gio.Settings.new('org.gnome.shell')
    pinned = pin_settings.get_strv('favorite-apps')
    if 'org.gnome.Settings.desktop' in pinned:
        home_present = 'org.saffroncore.Welcome.desktop' in pinned
        merged = [item for item in pinned if item != 'org.gnome.Settings.desktop'] if home_present else [
            'org.saffroncore.Welcome.desktop' if item == 'org.gnome.Settings.desktop' else item for item in pinned]
        pin_settings.set_strv('favorite-apps', merged)
        Gio.Settings.sync()
    settings_state.parent.mkdir(parents=True, exist_ok=True)
    settings_state.touch(mode=0o600)

state = Path(GLib.get_user_state_dir()) / 'saffroncore' / 'signature-desktop.json'
force = '--apply' in sys.argv
if force:
    Gio.Settings.new('org.gnome.desktop.interface').set_string('cursor-theme', 'SaffronCore-Cursor')
if state.exists() and not force:
    raise SystemExit(0)

interface = Gio.Settings.new('org.gnome.desktop.interface')
background = Gio.Settings.new('org.gnome.desktop.background')
shell = Gio.Settings.new('org.gnome.shell')
old = {
    'icon-theme': interface.get_string('icon-theme'),
    'picture-uri': background.get_string('picture-uri'),
    'picture-uri-dark': background.get_string('picture-uri-dark'),
    'enabled-extensions': shell.get_strv('enabled-extensions'),
    'favorite-apps': shell.get_strv('favorite-apps'),
}
# Persist before changing extension order: GNOME may reload this extension.
state.parent.mkdir(parents=True, exist_ok=True)
if not state.exists():
    state.write_text(json.dumps({'version': 1, 'previous': old}, indent=2) + '\n')
    state.chmod(0o600)

if force or old['icon-theme'] in ('Papirus', 'Papirus-Dark', 'Adwaita'):
    interface.set_string('icon-theme', 'SaffronCore')
for key in ('picture-uri', 'picture-uri-dark'):
    if force or old[key].startswith('file:///usr/share/backgrounds/saffroncore/'):
        background.set_string(key, 'file:///usr/share/backgrounds/saffroncore/orbit.svg')
if force:
    Gio.Settings.new('org.gnome.shell.extensions.saffroncore').set_boolean('show-desktop-cards', True)
favorites = ['org.saffroncore.Welcome.desktop', 'org.gnome.Nautilus.desktop', 'firefox-esr.desktop', 'org.saffroncore.Notes.desktop', 'org.gnome.Calendar.desktop',
             'org.gnome.Software.desktop']
previous_defaults = ['org.saffroncore.Ask.desktop', 'org.gnome.Nautilus.desktop', 'firefox-esr.desktop',
                     'org.saffroncore.Welcome.desktop', 'org.saffroncore.SystemUpdate.desktop']
if force or old['favorite-apps'] == previous_defaults:
    shell.set_strv('favorite-apps', favorites)
extensions = [item for item in old['enabled-extensions'] if item != 'dash-to-dock@micxgx.gmail.com']
if force and 'saffroncore@saffroncore.local' not in extensions:
    extensions.append('saffroncore@saffroncore.local')
shell.set_strv('enabled-extensions', extensions)
Gio.Settings.sync()
