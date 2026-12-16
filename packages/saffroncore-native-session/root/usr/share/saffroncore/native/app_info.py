"""Desktop entries are optional: X11 and developer apps may not install one."""
from gi.repository import Gio, GLib
import re

def lookup(name):
    if not isinstance(name,str) or not name or len(name)>512 or '/' in name or '\0' in name:
        return None
    try:
        return Gio.DesktopAppInfo.new(name if name.endswith('.desktop') else name+'.desktop')
    except (TypeError,ValueError,GLib.Error):
        return None


def launch(app, context):
    """Use a selected Flatpak entry's exported command, even with a stale bus.

    On the first Flatpak install, D-Bus can miss its newly created service
    directory and activate a same-ID Debian app instead. Keep the desktop file
    unchanged and let GIO expand its original Exec and file-forwarding tokens.
    Ordinary applications retain their standard D-Bus activation behavior.
    """
    # Wait for Android boot on managed Waydroid shortcuts. Keep custom
    # launch commands and independently configured runtimes unchanged.
    if isinstance(app, Gio.DesktopAppInfo):
        match = re.fullmatch(r'waydroid\.([A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+)\.desktop',
                             app.get_id() or '')
        if (match and len(match[1]) <= 255 and app.get_string('Exec') == 'waydroid app launch '+match[1]
                and GLib.file_test('/var/lib/saffroncore-android/enabled', GLib.FileTest.IS_REGULAR)):
            Gio.Subprocess.new(['/usr/bin/python3', '/usr/share/saffroncore/android_apps.py',
                                '--launch', match[1]], Gio.SubprocessFlags.NONE)
            return True
    if (isinstance(app, Gio.DesktopAppInfo) and app.get_string('X-Flatpak')
            and app.get_boolean('DBusActivatable')):
        with open(app.get_filename(), 'rb') as stream:
            data = stream.read(1024*1024+1)
        if len(data) > 1024*1024:
            raise ValueError('Desktop entry exceeds 1 MiB')
        keyfile = GLib.KeyFile()
        keyfile.load_from_bytes(GLib.Bytes.new(data), GLib.KeyFileFlags.KEEP_TRANSLATIONS)
        keyfile.set_boolean('Desktop Entry', 'DBusActivatable', False)
        app = Gio.DesktopAppInfo.new_from_keyfile(keyfile)
        if app is None:
            raise ValueError('Invalid Flatpak desktop entry')
    return app.launch([], context)
