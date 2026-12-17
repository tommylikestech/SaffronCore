"""Shared desktop preferences with a one-time, non-destructive Shelf migration.

The native session owns its pins. GNOME's adapter keeps using GNOME's pins.
Legacy dconf values remain readable after the GNOME Shell schema is removed.
"""
import os
import subprocess
from gi.repository import Gio, GLib


def desktop_app(name):
    """A saved pin can outlive its application; PyGObject raises for missing IDs."""
    if not isinstance(name, str) or not name or len(name) > 512 or '/' in name or '\0' in name:
        return None
    try:
        return Gio.DesktopAppInfo.new(name)
    except (TypeError, ValueError, GLib.Error):
        return None


def native_session():
    return (os.environ.get('XDG_SESSION_DESKTOP') == 'saffroncore-native'
            or 'SaffronCore' in os.environ.get('XDG_CURRENT_DESKTOP', '').split(':'))


def map_missing_pins(settings):
    # Preserve user order, third-party apps, unknown IDs and intentional gaps.
    # Replace only missing launchers with a real, installed equivalent.
    equivalents = {
        'org.gnome.Nautilus': 'thunar', 'org.gnome.Console': 'xfce4-terminal',
        'org.gnome.TextEditor': 'org.xfce.mousepad', 'org.gnome.Calendar': 'org.xfce.orage',
        'org.gnome.clocks': 'org.saffroncore.Clock', 'org.gnome.Calculator': 'galculator',
        'org.gnome.SystemMonitor': 'org.saffroncore.Monitor', 'org.gnome.Loupe': 'org.xfce.ristretto',
        'org.gnome.Papers': 'qpdfview', 'org.gnome.FileRoller': 'xarchiver',
        'org.gnome.Totem': 'mpv', 'org.gnome.baobab': 'qdirstat',
    }
    original = settings.get_strv('favorite-apps')
    selected = []
    for entry in original:
        name = equivalents.get(entry.removesuffix('.desktop'))
        if name and not desktop_app(entry) and desktop_app(name+'.desktop'):
            entry = name+'.desktop'
            if entry in original or entry in selected:
                continue
        selected.append(entry)
    if selected != original:
        settings.set_strv('favorite-apps', selected)
    return settings


def pinned_settings(native=None):
    source = Gio.SettingsSchemaSource.get_default()
    legacy = source.lookup('org.gnome.shell', True)
    if native is None:
        native = native_session() or legacy is None
    if not native and legacy:
        return Gio.Settings.new_full(legacy, None, None)
    own = Gio.Settings.new('org.saffroncore.desktop')
    if own.get_boolean('favorites-migrated'):
        return map_missing_pins(own)
    # Respect preconfigured pins, including an intentionally empty Shelf.
    if own.get_user_value('favorite-apps') is None:
        previous = None
        if legacy:
            previous = Gio.Settings.new_full(legacy, None, None).get_value('favorite-apps')
        elif os.environ.get('GSETTINGS_BACKEND') != 'memory':
            try:
                result = subprocess.run(['dconf', 'read', '/org/gnome/shell/favorite-apps'],
                    capture_output=True, text=True, timeout=2, check=True)
                if result.stdout.strip():
                    previous = GLib.Variant.parse(GLib.VariantType.new('as'),
                                                  result.stdout.strip(), None, None)
            except (OSError, subprocess.SubprocessError, GLib.Error):
                # A transient read failure must not permanently mark migration done.
                return own
        if previous is not None:
            own.set_value('favorite-apps', previous)
    own.set_boolean('favorites-migrated', True)
    map_missing_pins(own)
    Gio.Settings.sync()
    return own
