#!/usr/bin/python3
"""Exercise the installed APK handler as a desktop user in a disposable VM."""
import os
from pathlib import Path
import sys
import tempfile

assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
assert os.geteuid() != 0 and os.environ['XDG_SESSION_DESKTOP'] == 'saffroncore-native'
sys.path.insert(0, '/usr/share/saffroncore')
import android_apps as android
from gi.repository import GLib, Gio

handler = Gio.AppInfo.get_default_for_type(android.MIME, False)
assert handler.get_id() == 'org.saffroncore.Android.desktop'
assert handler.get_boolean('DBusActivatable') and handler.supports_uris()
assert os.access(handler.get_executable(), os.X_OK)
service = Path('/usr/share/dbus-1/services/org.saffroncore.Android.service')
assert 'Exec=' + handler.get_executable() + ' --gapplication-service' in service.read_text()

app = android.Android()
app.set_application_id('org.saffroncore.ApkOpenTest')
app.register(None)


def check(files):
    app.open(files, '')
    loop = GLib.MainLoop()

    def ready():
        if app.window and app.window.get_mapped() and not app.busy:
            loop.quit()
        return GLib.SOURCE_CONTINUE

    def timeout():
        loop.quit()
        return GLib.SOURCE_CONTINUE

    timer = GLib.timeout_add(32, ready)
    guard = GLib.timeout_add_seconds(10, timeout)
    loop.run()
    GLib.source_remove(timer)
    GLib.source_remove(guard)
    assert app.window and app.window.get_mapped() and not app.busy, (
        app.window, app.window and app.window.get_mapped(), app.busy, app.path,
        app.window and app.status.get_text())
    assert app.window.get_title() == 'SaffronCore APK Installer'
    assert app.status.get_visible() and app.status.get_text()
    assert [button.get_label() for button in app.actions] == [
        'Choose APK…', 'Cancel' if app.path else 'Close']


try:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'F-Droid (1) #100% café.apk'
        path.write_bytes(b'incomplete download')
        file = Gio.File.new_for_uri(path.as_uri())
        check([file])
        assert app.path == path and 'not an Android package' in app.status.get_text()
        first = app.window
        check([file, file])
        assert app.path is None and not app.staged and app.window is first
        check([Gio.File.new_for_uri('https://example.invalid/file.apk')])
        assert 'Downloads' in app.status.get_text() and not app.staged
        path.unlink()
        check([file])
        assert not app.staged and not app.package_id and app.window is first
        assert len(app.get_windows()) == 1
    print('PASS: desktop registration, URI decoding, one reusable window, multi-file, remote, broken and missing APK feedback')
finally:
    if app.window:
        app.window.close()
    app.quit()
    app.cleanup()
