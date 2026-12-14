"""On-demand Android compatibility for the native desktop. Never run as root."""
import configparser
import fcntl
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import threading
import time
import zipfile

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gio, GLib, Gtk

SETUP = '/usr/libexec/saffroncore-android-setup'
FLAG = Path('/var/lib/saffroncore-android/enabled')
WAYDROID = '/usr/bin/waydroid'
CONFIG = Path('/var/lib/waydroid/waydroid.cfg')
MIME = 'application/vnd.android.package-archive'


def enabled():
    if not FLAG.is_file() or not Path(WAYDROID).is_file():
        return False
    config = configparser.ConfigParser(interpolation=None)
    try:
        config.read(CONFIG)
        info = config['waydroid']
        return (info.get('system_ota') == 'https://ota.waydro.id/system/lineage/waydroid_x86_64/VANILLA.json'
                and info.get('vendor_ota') == 'https://ota.waydro.id/vendor/waydroid_x86_64/MAINLINE.json'
                and info.get('images_path') == '/var/lib/waydroid/images')
    except (OSError, KeyError, configparser.Error):
        return False


def command(*argv, timeout=30):
    result = subprocess.run(argv, capture_output=True, text=True, errors='replace', timeout=timeout)
    if result.returncode:
        if argv[0] == 'pkexec' and result.returncode == 126:
            raise RuntimeError('Authorization cancelled.')
        details = result.stderr.strip().splitlines()
        raise RuntimeError(details[-1][:300] if details else 'The command did not complete. Check the Android runtime.')
    return result.stdout


def session():
    if not enabled():
        raise RuntimeError('Enable the supported Vanilla image before starting Android.')
    if not os.environ.get('WAYLAND_DISPLAY'):
        raise RuntimeError('Sign in to the SaffronCore Wayland desktop first.')
    if not re.search(r'Session:\s+RUNNING', command(WAYDROID, 'status')):
        command('systemd-run', '--user', '--collect', '--unit=saffroncore-android',
                '--setenv=WAYLAND_DISPLAY='+os.environ['WAYLAND_DISPLAY'], WAYDROID, 'session', 'start')
    for _ in range(60):
        if 'packageName: com.android.settings' in command(WAYDROID, 'app', 'list', timeout=12):
            return
        time.sleep(1)
    raise RuntimeError('Android did not become ready. Stop the session and check graphics support before trying again.')


def stage_apk(path, destination):
    """Keep a private snapshot, so the reviewed file is the one handed to Android."""
    if path.suffix.lower() != '.apk' or not stat.S_ISREG(path.lstat().st_mode):
        raise RuntimeError('Choose a local, regular .apk file.')
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as src:
        info = os.fstat(src.fileno())
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= 1024**3:
            raise RuntimeError('Choose a nonempty, standalone APK up to 1 GiB.')
        with destination.open('xb') as dst:
            copied = 0
            while chunk := src.read(1024 * 1024):
                copied += len(chunk)
                if copied > info.st_size:
                    raise RuntimeError('The APK changed. Open it again.')
                dst.write(chunk)
            if copied != info.st_size:
                raise RuntimeError('The APK changed. Open it again.')
    # Reject obvious non-APKs even before opting into the runtime download.
    if not zipfile.is_zipfile(destination):
        raise RuntimeError('This file is not an Android package. Choose a standalone APK.')


def inspect_apk(apk):
    try:
        data = command('/usr/bin/aapt', 'dump', 'badging', str(apk))
    except RuntimeError:
        raise RuntimeError('This file is not a readable Android app. Choose a standalone APK.')
    package = re.search(r"^package: name='([a-zA-Z0-9_.]+)'", data)
    if not package or " split='" in data.splitlines()[0]:
        raise RuntimeError('Split APKs and app bundles are unsupported. Choose a standalone APK.')
    abi = re.search(r'^native-code: (.+)$', data, re.M)
    if abi and "'x86" not in abi[1]:
        raise RuntimeError('This APK needs a different CPU. Choose the x86-64 or universal version.')
    return package.group(1)


def install(apk, package_id):
    if not enabled():
        raise RuntimeError('Enable Android before installing an APK.')
    # Waydroid shares a single staging name per user. Serialize concurrent installs.
    with open(Path(GLib.get_user_runtime_dir())/'saffroncore-apk.lock', 'a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('Another APK is being installed. Try again when it finishes.')
        session()
        existing = ('packageName: '+package_id) in command(WAYDROID, 'app', 'list').splitlines()
        command(WAYDROID, 'app', 'install', str(apk), timeout=180)
        # Waydroid sometimes exits zero on failure. Verify the launchable app list.
        for _ in range(12):
            if ('packageName: '+package_id) in command(WAYDROID, 'app', 'list').splitlines():
                if existing:
                    return 'Android already lists '+package_id+'. Check the version in Android Settings.'
                return 'Installed '+package_id+'. Open it from your App Library or Android.'
            time.sleep(1)
        raise RuntimeError('Could not confirm installation. Check Android Settings for this app. It may be incompatible or have no launcher.')


class Android(Adw.Application):
    def __init__(self, path=None):
        super().__init__(application_id='org.saffroncore.Android', flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.path = path
        self.opened_file = path is not None
        self.temporary = self.staged = self.package_id = None
        self.finished = False
        self.connect('shutdown', self.cleanup)
        self.busy = False

    def do_activate(self):
        self.window = Adw.ApplicationWindow(application=self, title='Android apps',
                                            default_width=478, default_height=484 if self.path else 570)
        self.window.connect('close-request', lambda *_: self.busy)
        bar = Adw.ToolbarView()
        self.window.set_content(bar)
        bar.add_top_bar(Adw.HeaderBar())
        clamp = Adw.Clamp(maximum_size=470)
        bar.set_content(clamp)
        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        clamp.set_child(panel)
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        panel.append(scroll)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14,
                      margin_start=24, margin_end=24, margin_top=8, margin_bottom=12)
        scroll.set_child(box)
        box.append(Gtk.Image(icon_name='phone-symbolic', pixel_size=44))
        self.title = Gtk.Label(css_classes=['title-1'], wrap=True)
        box.append(self.title)
        self.description = Gtk.Label(wrap=True, xalign=0)
        box.append(self.description)
        self.notice = Gtk.Label(wrap=True, xalign=0, css_classes=['dim-label'], label=(
            'Only install apps you trust. Choose standalone x86-64 or universal APKs. '
            'Apps requiring Google services may not work.'))
        box.append(self.notice)
        self.status = Gtk.Label(wrap=True, xalign=0, selectable=True)
        box.append(self.status)
        self.spinner = Gtk.Spinner(visible=False)
        box.append(self.spinner)
        self.actions = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8,
                               margin_start=24, margin_end=24, margin_top=8, margin_bottom=20)
        panel.append(self.actions)
        self.begin()
        self.window.present()

    def cleanup(self, *_):
        if self.temporary:
            self.temporary.cleanup()
        self.temporary = self.staged = self.package_id = None

    def begin(self):
        if not self.path:
            self.refresh()
            return
        self.cleanup()
        self.refresh()
        self.start('Checking the APK…', self.review)

    def review(self):
        if not self.staged:
            self.temporary = tempfile.TemporaryDirectory(prefix='saffroncore-apk-')
            snapshot = Path(self.temporary.name) / 'package.apk'
            stage_apk(self.path, snapshot)
            self.staged = snapshot
        if enabled():
            self.package_id = inspect_apk(self.staged)
        return ''

    def refresh(self, message=''):
        while self.actions.get_first_child():
            self.actions.remove(self.actions.get_first_child())
        self.status.set_text(message)
        self.status.set_visible(bool(message))
        self.actions.set_orientation(Gtk.Orientation.HORIZONTAL if self.opened_file else Gtk.Orientation.VERTICAL)
        self.actions.set_homogeneous(self.opened_file)
        runtime = enabled()
        if self.finished:
            self.title.set_text('Installation complete' if message.startswith('Installed ') else 'Check the app version')
            self.description.set_visible(False)
            self.notice.set_visible(False)
        elif self.path and (not self.staged or (runtime and not self.package_id)):
            self.title.set_text('Check this APK' if message else 'Preparing installation')
            self.description.set_text(self.path.name)
        elif not runtime:
            self.title.set_text('Enable Android apps?')
            self.description.set_text((self.path.name+'\n\n' if self.path else '') +
                'This experimental feature adds Debian Backports, installs Waydroid and downloads Android without Google services. You’ll need 5 GiB free and administrator approval.' +
                (' You’ll confirm your APK separately.' if self.path else ''))
            self.action('Enable Android', 'Enabling Android… This can take several minutes.', self.enable, True)
        elif self.path:
            self.title.set_text('Install this APK?')
            self.description.set_text(self.path.name+'\n'+self.package_id+
                '\n\nThis starts Android and installs the app in your session. An existing app with the same ID may be updated.')
            self.action('Install APK', 'Starting Android and installing the app…', self.submit, True)
        else:
            self.title.set_text('Android · Experimental')
            self.description.set_text('Vanilla Android is enabled. Open an APK in Files or choose one here. Stopping your session keeps your Android apps and data.')
            choose = Gtk.Button(label='Choose APK…', css_classes=['suggested-action', 'pill'])
            choose.connect('clicked', self.choose)
            self.actions.append(choose)
            self.action('Open Android', 'Starting Android…', self.open_android)
            self.action('Stop my session', 'Stopping Android…', self.stop)
            disable = Gtk.Button(label='Disable on this device…', css_classes=['pill'])
            disable.connect('clicked', self.confirm_disable)
            self.actions.append(disable)
        close = Gtk.Button(label='Cancel' if self.path else 'Close', css_classes=['flat'])
        close.connect('clicked', lambda *_: self.window.close())
        self.actions.append(close)

    def action(self, title, progress, task, primary=False):
        button = Gtk.Button(label=title, css_classes=['suggested-action','pill'] if primary else ['pill'])
        button.connect('clicked', lambda *_: self.start(progress, task))
        self.actions.append(button)

    def start(self, progress, task):
        if self.busy:
            return
        self.busy = True
        self.actions.set_sensitive(False)
        self.spinner.set_visible(True)
        self.spinner.start()
        self.status.set_text(progress)
        self.status.set_visible(True)

        def work():
            try:
                result = task()
            except subprocess.TimeoutExpired:
                result = 'This operation timed out. Check your network and Android session.'
            except (OSError, RuntimeError, ValueError) as error:
                result = str(error)
            GLib.idle_add(self.complete, result)

        threading.Thread(target=work, daemon=True).start()

    def complete(self, result):
        self.busy = False
        self.actions.set_sensitive(True)
        self.spinner.stop()
        self.spinner.set_visible(False)
        self.refresh(result)

    def choose(self, *_):
        def chosen(dialog, result):
            try:
                path = dialog.open_finish(result).get_path()
                if path:
                    self.path = Path(path)
                    self.begin()
                else:
                    self.refresh('Copy the APK to a local folder first.')
            except GLib.Error:
                return
        files = Gtk.FileFilter()
        files.add_pattern('*.apk')
        files.add_pattern('*.APK')
        files.set_name('Android packages')
        dialog = Gtk.FileDialog(title='Choose Android package', default_filter=files)
        dialog.open(self.window, None, chosen)

    def enable(self):
        command('pkexec', SETUP, 'enable', timeout=6000)
        if self.path and enabled():
            return self.review()
        return 'Android enabled.' if enabled() else 'Could not verify the Vanilla image.'

    def submit(self):
        message = install(self.staged, self.package_id)
        self.cleanup()
        self.path = None
        self.finished = self.opened_file
        return message

    def open_android(self):
        session()
        command('systemd-run', '--user', '--collect', WAYDROID, 'show-full-ui')
        return 'Android is running.'

    def stop(self):
        command(WAYDROID, 'session', 'stop')
        return 'Android session stopped.'

    def confirm_disable(self, *_):
        dialog = Adw.AlertDialog(heading='Disable Android for everyone?',
            body='This stops running Android apps on this computer. Save your work first. Apps and data will stay on disk.')
        dialog.add_response('cancel', 'Cancel')
        dialog.add_response('disable', 'Disable Android')
        dialog.set_response_appearance('disable', Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response('cancel')
        dialog.set_close_response('cancel')
        dialog.connect('response', lambda _d, choice: self.start('Disabling Android…', self.disable)
                       if choice == 'disable' else None)
        dialog.present(self.window)

    def disable(self):
        command('pkexec', SETUP, 'disable', timeout=120)
        return 'Android is disabled for all users. Packages and data were kept.'


if __name__ == '__main__':
    if os.geteuid() == 0 or len(sys.argv) > 2:
        sys.exit('Open Android apps as a desktop user with at most one APK.')
    sys.exit(Android(Path(sys.argv[1]) if len(sys.argv) == 2 else None).run([sys.argv[0]]))
