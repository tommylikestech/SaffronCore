"""On-demand Android compatibility for the native desktop. Never run as root."""
import configparser
import fcntl
import hashlib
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
FDROID_ID = 'org.fdroid.fdroid'
FDROID_URL = 'https://f-droid.org/F-Droid.apk'
# https://f-droid.org/docs/Release_Channels_and_Signing_Keys/
FDROID_SIGNER = '43238d512c1e5eb2d6569f4a3afbf5523418b82e0a3ed1552770abb9a9c9ccab'


def enabled():
    config = configparser.ConfigParser(interpolation=None)
    try:
        if not FLAG.is_file() or not Path(WAYDROID).is_file():
            return False
        config.read(CONFIG)
        info = config['waydroid']
        return (info.get('system_ota') == 'https://ota.waydro.id/system/lineage/waydroid_x86_64/VANILLA.json'
                and info.get('vendor_ota') == 'https://ota.waydro.id/vendor/waydroid_x86_64/MAINLINE.json'
                and info.get('images_path') == '/var/lib/waydroid/images')
    except (OSError, KeyError, UnicodeError, configparser.Error):
        return False


def command(*argv, timeout=30):
    result = subprocess.run(argv, capture_output=True, text=True, errors='replace', timeout=timeout,
                            env=dict(os.environ, LC_ALL='C.UTF-8'))
    if result.returncode:
        if argv[0] == 'pkexec' and result.returncode == 126:
            raise RuntimeError('Authorization cancelled.')
        details = [line for line in result.stderr.strip().splitlines() if line.strip()]
        raise RuntimeError(details[-1][:300] if details else 'The command did not complete. Check the Android runtime.')
    if argv[0] == WAYDROID:
        for line in reversed(result.stderr.splitlines()):
            if any(part in line.lower() for part in ('error:', 'failed to access', 'session is stopped')):
                raise RuntimeError(line[:300])
    return result.stdout


def wait_for_apps(deadline, progress):
    # A first boot may wait for Binder for longer than a single probe.
    # Retry read-only operations, never replay an installation.
    attempts = 0
    while (left := deadline - time.monotonic()) > 0:
        try:
            result = command(WAYDROID, 'app', 'list', timeout=min(left, 15))
            left = deadline - time.monotonic()
            if 'packageName: com.android.settings' in result.splitlines() and left > 0:
                # The package manager can advertise Settings before the Android
                # user is ready. A launch at that point can disappear behind boot.
                boot = command(WAYDROID, 'prop', 'get', 'sys.boot_completed', timeout=min(left, 10))
                if boot.strip() == '1':
                    return result.splitlines()
        except (subprocess.TimeoutExpired, RuntimeError):
            pass
        attempts += 1
        left = deadline - time.monotonic()
        if left <= 0:
            break
        progress(f'Waiting for Android apps to finish starting… {int(left)} seconds remaining.')
        time.sleep(min(left, attempts, 3))
    raise RuntimeError('Android started but its app service did not respond. Use Stop my session and try again. '
                       'If it keeps timing out, try compatibility graphics in Android apps.')


def session(progress=lambda _: None):
    if not enabled():
        raise RuntimeError('Enable the supported Vanilla image before starting Android.')
    if not os.environ.get('WAYLAND_DISPLAY'):
        raise RuntimeError('Sign in to the SaffronCore Wayland desktop first.')
    progress('Checking the Android container…')
    deadline = time.monotonic() + 150
    try:
        command('systemctl', 'is-active', '--quiet', 'waydroid-container.service', timeout=10)
    except (RuntimeError, subprocess.TimeoutExpired):
        raise RuntimeError('The Android container is stopped. Choose Repair Android in Android apps.')
    try:
        status = command(WAYDROID, 'status', timeout=10)
    except subprocess.TimeoutExpired:
        raise RuntimeError('Waydroid status timed out. Choose Repair Android in Android apps.')
    owner = re.search(r'Session user:.*\((\d+)\)', status)
    if owner and int(owner[1]) != os.getuid():
        raise RuntimeError('Another account is using Android. Wait for that session to stop.')
    if not re.search(r'Session:\s+RUNNING', status):
        progress('Starting Android. First boot can take a couple of minutes…')
        try:
            command('systemd-run', '--user', '--collect', '--unit=saffroncore-android',
                    '--setenv=WAYLAND_DISPLAY='+os.environ['WAYLAND_DISPLAY'],
                    WAYDROID, 'session', 'start', timeout=12)
        except (RuntimeError, subprocess.TimeoutExpired):
            # A concurrent Open Android or Install APK may own this startup.
            command('systemctl', '--user', 'is-active', '--quiet', 'saffroncore-android', timeout=8)
    return wait_for_apps(deadline, progress)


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
            after = os.fstat(src.fileno())
            if copied != info.st_size or after.st_ctime_ns != info.st_ctime_ns:
                raise RuntimeError('The APK changed. Open it again.')
    # Reject obvious non-APKs even before opting into the runtime download.
    if not zipfile.is_zipfile(destination):
        raise RuntimeError('This file is not an Android package. Choose a standalone APK.')


def verifier_ready():
    return all(os.access('/usr/bin/'+tool, os.X_OK) for tool in ('apksigner', 'aapt', 'bwrap'))


def apk_digest(apk):
    with apk.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').digest()


def inspect_apk(apk):
    # Debian 13 uses OpenJDK 21 for apksigner. Both parsers run without a
    # network, user files, or access to the desktop session.
    sandbox = ['/usr/bin/bwrap', '--unshare-all', '--unshare-user', '--die-with-parent',
               '--new-session', '--clearenv', '--setenv', 'LANG', 'C.UTF-8',
               '--setenv', 'PATH', '/usr/bin', '--setenv', 'HOME', '/tmp',
               '--ro-bind', '/usr', '/usr', '--symlink', 'usr/lib', '/lib',
               '--symlink', 'usr/lib64', '/lib64', '--symlink', 'usr/bin', '/bin',
               '--ro-bind', '/etc/alternatives', '/etc/alternatives',
               '--ro-bind', '/etc/java-21-openjdk', '/etc/java-21-openjdk',
               '--dev', '/dev', '--proc', '/proc', '--size', '67108864', '--tmpfs', '/tmp',
               '--ro-bind', str(apk), '/sample.apk', '--chdir', '/tmp']
    try:
        signature = command(*sandbox, '/usr/bin/apksigner', 'verify', '--print-certs', '/sample.apk', timeout=75)
    except RuntimeError as exc:
        raise RuntimeError('APK signature verification failed. Check the file and Android verification tools.') from exc
    fingerprint = re.search(r'^Signer #1 certificate SHA-256 digest: ([0-9a-fA-F]{64})$', signature, re.M)
    if not fingerprint:
        raise RuntimeError('No verified APK signer found.')
    if re.search(r'^Signer #2 certificate SHA-256 digest:', signature, re.M):
        raise RuntimeError('Multiple APK signers cannot be reviewed in this installer.')
    try:
        data = command(*sandbox, '/usr/bin/aapt', 'dump', 'badging', '/sample.apk')
    except RuntimeError:
        raise RuntimeError('This file is not a readable Android app. Choose a standalone APK.')
    package = re.search(r"^package: name='([a-zA-Z0-9_.]+)'", data)
    if (not package or " split='" in data.splitlines()[0] or len(package[1]) > 255
            or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+', package[1])):
        raise RuntimeError('Split APKs and app bundles are unsupported. Choose a standalone APK.')
    abi = re.search(r'^native-code: (.+)$', data, re.M)
    if abi and not ({"'x86'", "'x86_64'"} & set(abi[1].split())):
        raise RuntimeError('This APK needs a different CPU. Choose the x86-64 or universal version.')
    sdk = re.search(r"^sdkVersion:'(\d+)'", data, re.M)
    return package.group(1), fingerprint[1].lower(), int(sdk[1]) if sdk else 1


def download_fdroid(destination):
    """Optional download into the private review directory. Never install here."""
    import urllib.request
    limit = 64 * 1024 * 1024
    deadline = time.monotonic() + 120
    with urllib.request.urlopen(FDROID_URL, timeout=20) as response, destination.open('xb') as out:
        if response.geturl() != FDROID_URL or response.status != 200:
            raise RuntimeError('Unexpected F-Droid download address. Try again later.')
        while chunk := response.read1(256 * 1024):
            if time.monotonic() > deadline or out.tell() + len(chunk) > limit:
                raise RuntimeError('F-Droid download timed out or exceeded 64 MiB.')
            out.write(chunk)


def launcher_stamp(package):
    # This entry can also be written during Android's user-unlock scan,
    # before an install started on cold boot is actually ready.
    path = Path(GLib.get_user_data_dir())/'applications'/('waydroid.'+package+'.desktop')
    try:
        info = path.lstat()
        if stat.S_ISREG(info.st_mode) and info.st_size:
            return info.st_ino, info.st_ctime_ns
    except OSError:
        pass
    return None


def installed_copy(package, digest, size):
    """Only skip installation for the same bytes in this user's managed runtime."""
    folder = Path(GLib.get_user_data_dir())/'waydroid/data/app'
    try:
        for entry in folder.glob('~~*/'+package+'-*/base.apk'):
            if entry.parent.parent.is_symlink() or entry.parent.is_symlink():
                continue
            info = entry.lstat()
            if stat.S_ISREG(info.st_mode) and info.st_size == size and apk_digest(entry) == digest:
                return True
    except OSError:
        pass
    return False


def installer_busy():
    """Observe the managed user's Android installer without root or ADB."""
    # Android can advertise a frozen app before ART finishes compiling it.
    # The active system installer session outlives that freeze. Android 13
    # stores this as binary XML. Also handle the text XML representation.
    path = Path(GLib.get_user_data_dir())/'waydroid/data/system/install_sessions.xml'
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                return None
            data = stream.read(256 * 1024)
    except OSError:
        return None
    if b'sessions' not in data:
        return None
    return (b'installerPackageName\x00\x07android' in data or
            b'installerPackageName="android"' in data)


def wait_for_launcher(package, previous, deadline):
    # Do not issue repeated installs or start the app while dex compilation
    # is in progress. A successful CLI exit alone does not prove installation.
    observed = None
    since = time.monotonic()
    while (left := deadline - time.monotonic()) > 0:
        current = launcher_stamp(package)
        if current != observed:
            observed, since = current, time.monotonic()
        if current and current != previous:
            busy = installer_busy()
            # If a future runtime hides the session file, allow the launcher
            # to settle instead of racing the first package-list result.
            if busy or time.monotonic() - since < (5 if busy is None else .6):
                time.sleep(min(.4, left))
                continue
            try:
                apps = command(WAYDROID, 'app', 'list', timeout=min(10, left)).splitlines()
                if 'packageName: '+package in apps and launcher_stamp(package) == current and not installer_busy():
                    return
            except (RuntimeError, subprocess.TimeoutExpired):
                pass
        time.sleep(min(.4, left))
    raise RuntimeError('Android did not confirm a new launcher. Check Android Settings for an incompatible version, missing launcher or different signer. No automatic retry was made.')


def launch(package, progress, ready=False):
    if not ready and 'packageName: '+package not in session(progress):
        return False
    progress('Opening '+package+'…')
    try:
        command(WAYDROID, 'app', 'launch', package, timeout=25)
        # Single-app mode can hide Android's installer and permission prompts.
        if command(WAYDROID, 'prop', 'get', 'persist.waydroid.multi_windows', timeout=8).strip().lower() not in ('1', 'true'):
            command(WAYDROID, 'show-full-ui', timeout=25)
    except subprocess.TimeoutExpired:
        raise RuntimeError('The app did not open in time. Try Open Android or Repair Android.')
    return True


def install(apk, package_id, progress=lambda _: None, digest=None, min_sdk=1):
    if not enabled():
        raise RuntimeError('Enable Android before installing an APK.')
    if not digest:
        raise RuntimeError('Review the APK first.')
    # Waydroid shares a single staging name per user. Serialize concurrent installs.
    with open(Path(GLib.get_user_runtime_dir())/'saffroncore-apk.lock', 'a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('Another APK is being installed. Try again when it finishes.')
        existing = ('packageName: '+package_id) in session(progress)
        sdk = command(WAYDROID, 'prop', 'get', 'ro.build.version.sdk', timeout=15).strip()
        if sdk.isdigit() and int(sdk) < min_sdk:
            raise RuntimeError(f'This APK needs Android API {min_sdk}. The installed image provides API {sdk}.')
        if apk_digest(apk) != digest:
            raise RuntimeError('The reviewed APK changed. Reopen it to check the signature again.')
        if existing and installed_copy(package_id, digest, apk.stat().st_size):
            return 'This version is already installed.'
        before = launcher_stamp(package_id)
        progress('Installing the reviewed APK…')
        try:
            command(WAYDROID, 'app', 'install', str(apk), timeout=180)
        except subprocess.TimeoutExpired:
            raise RuntimeError('Android did not confirm installation. Check the app in Android before retrying.')
        progress('Waiting for Android to finish preparing the app…')
        wait_for_launcher(package_id, before, time.monotonic() + 90)
        return 'Android registered '+package_id+'.'


class Android(Adw.Application):
    def __init__(self, path=None, package=None):
        # Keep package shortcuts separate from the file review window. A
        # shortcut must never inherit the installer's pending APK.
        flags = Gio.ApplicationFlags.NON_UNIQUE if package else Gio.ApplicationFlags.HANDLES_OPEN
        super().__init__(application_id='org.saffroncore.Android', flags=flags)
        self.window = None
        self.connect('open', self.open_files)
        self.path = path
        self.requested_package = package
        self.opened_file = path is not None
        self.temporary = self.staged = self.package_id = None
        self.finished = False
        self.fdroid = False
        self.launched = False
        self.connect('shutdown', self.cleanup)
        self.busy = False

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.show_window()
        self.begin()

    def open_files(self, _app, files, count, _hint):
        # Handle both org.freedesktop.Application.Open and command-line
        # activation. Gio decodes file:// URIs and portal paths exactly once.
        if self.busy:
            self.window.present()
            self.status.set_text('Android Apps is busy. Open the new APK again when this step finishes.')
            return
        self.cleanup()
        self.opened_file = True
        self.launched = self.finished = self.fdroid = False
        self.path = None
        self.show_window()
        path = files[0].get_path() if count == 1 and files[0].is_native() else None
        if not path:
            self.refresh('Save one APK in Downloads, then open it from Files.')
            return
        self.path = Path(path)
        self.begin()

    def show_window(self):
        if self.window:
            self.window.set_title('SaffronCore APK Installer')
            self.window.present()
            return
        title = 'SaffronCore APK Installer' if self.opened_file else 'Android Apps'
        self.window = Adw.ApplicationWindow(application=self, title=title,
                                            default_width=500, default_height=570 if self.opened_file else 678)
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
        self.status = Gtk.Label(wrap=True, xalign=0, selectable=True)
        self.spinner = Gtk.Spinner(visible=False)
        box.append(self.notice)
        self.status.set_margin_start(24)
        self.status.set_margin_end(24)
        self.status.set_max_width_chars(46)
        panel.append(self.spinner)
        panel.append(self.status)
        self.actions = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8,
                               margin_start=24, margin_end=24, margin_top=8, margin_bottom=20)
        panel.append(self.actions)
        # Map the window before reading any configuration or APK bytes.
        self.window.present()

    def cleanup(self, *_):
        if self.temporary:
            self.temporary.cleanup()
        self.temporary = self.staged = self.package_id = None
        self.digest = self.signer = self.min_sdk = None

    def begin(self):
        if not self.path:
            self.refresh()
            if self.requested_package and enabled():
                self.start('Starting Android…', self.open_requested)
            return
        self.cleanup()
        self.finished = self.launched = self.fdroid = False
        self.window.set_title('SaffronCore APK Installer')
        self.refresh()
        self.start('Checking the APK…', self.review)

    def review(self):
        if not self.staged:
            self.temporary = tempfile.TemporaryDirectory(prefix='saffroncore-apk-')
            snapshot = Path(self.temporary.name) / 'package.apk'
            stage_apk(self.path, snapshot)
            self.staged = snapshot
        if enabled() and verifier_ready():
            self.digest = apk_digest(self.staged)
            package, signer, sdk = inspect_apk(self.staged)
            if self.fdroid and (package != FDROID_ID or signer != FDROID_SIGNER):
                raise RuntimeError('The package does not match the official F-Droid signing certificate.')
            self.package_id, self.signer, self.min_sdk = package, signer, sdk
            if installed_copy(package, self.digest, self.staged.stat().st_size) and launch(package, self.progress):
                self.finished = self.launched = True
                return 'Asked Android to open '+package+'.'
        return ''

    def get_fdroid(self):
        self.cleanup()
        self.temporary = tempfile.TemporaryDirectory(prefix='saffroncore-apk-')
        snapshot = Path(self.temporary.name) / 'F-Droid.apk'
        download_fdroid(snapshot)
        self.fdroid = True
        self.path = Path('F-Droid.apk')
        self.staged = snapshot
        return self.review()

    def refresh(self, message=''):
        while self.actions.get_first_child():
            self.actions.remove(self.actions.get_first_child())
        self.status.set_text(message)
        self.status.set_visible(bool(message))
        self.description.set_visible(True)
        self.notice.set_visible(True)
        name = os.fsencode(self.path.name).decode('utf-8', 'replace') if self.path else ''
        horizontal = self.opened_file and not self.finished
        self.actions.set_orientation(Gtk.Orientation.HORIZONTAL if horizontal else Gtk.Orientation.VERTICAL)
        self.actions.set_homogeneous(horizontal)
        runtime = enabled()
        if self.opened_file and not self.path:
            self.title.set_text('Choose one Android package')
            self.description.set_text('The installer needs one local .apk file.')
        elif self.finished:
            self.title.set_text('Open requested' if self.launched else 'Try opening the app again')
            self.description.set_visible(False)
            self.notice.set_visible(False)
            self.action('Open app', 'Opening the app…', self.reopen, True)
            self.action('Open Android', 'Starting Android…', self.open_android)
        elif self.path and self.staged and runtime and not verifier_ready():
            self.title.set_text('Set up APK verification')
            self.description.set_text('Install Debian’s APK signature checker, Java runtime and sandbox tools. '
                                      'You will confirm the app separately.')
            self.action('Set up', 'Installing verification tools…', self.verify_tools, True)
        elif self.path and (not self.staged or (runtime and not self.package_id)):
            self.title.set_text('Check this APK' if message else 'Preparing installation')
            self.description.set_text(name)
        elif not runtime:
            self.title.set_text('Enable Android apps?')
            self.description.set_text((name+'\n\n' if self.path else '') +
                'This experimental feature adds Debian Backports, installs Waydroid and downloads Android without Google services. You’ll need 5 GiB free and administrator approval.' +
                (' You’ll confirm your APK separately.' if self.path else ''))
            self.action('Enable Android', 'Enabling Android… This can take several minutes.', self.enable, True)
        elif self.path:
            self.title.set_text('Install and open this app?')
            self.description.set_text(name+'\n'+self.package_id+'\n\nSigner SHA-256\n'+
                '\n'.join(self.signer[i:i+32] for i in (0, 32))+
                '\n\nThis installs and opens the app. An existing version may be updated. Opening the same APK again will start the installed app.')
            self.action('Install & open', 'Starting Android and installing the app…', self.submit, True)
        else:
            self.title.set_text('Android · Experimental')
            self.description.set_text('Open an APK in Files or get F-Droid from f-droid.org. To install apps from F-Droid, Android will ask whether to allow that source.')
            choose = Gtk.Button(label='Choose APK…', css_classes=['suggested-action', 'pill'])
            choose.connect('clicked', self.choose)
            self.actions.append(choose)
            self.action('Get F-Droid', 'Downloading and verifying F-Droid…', self.get_fdroid)
            self.action('Open Android', 'Starting Android…', self.open_android)
            self.action('Stop my session', 'Stopping Android…', self.stop)
            repair = Gtk.Button(label='Repair Android…', css_classes=['pill'])
            repair.connect('clicked', self.repair)
            self.actions.append(repair)
            disable = Gtk.Button(label='Disable on this device…', css_classes=['pill'])
            disable.connect('clicked', self.confirm_disable)
            self.actions.append(disable)
        if self.opened_file and (not self.path or (message and not self.package_id)):
            choose = Gtk.Button(label='Choose APK…', css_classes=['pill'])
            choose.connect('clicked', self.choose)
            self.actions.append(choose)
        if runtime and self.path and message and not self.busy and not self.launched and self.package_id:
            repair = Gtk.Button(label='Repair Android…', css_classes=['pill'])
            repair.connect('clicked', self.repair)
            self.actions.append(repair)
            self.actions.set_orientation(Gtk.Orientation.VERTICAL)
        close = Gtk.Button(label='Cancel' if self.path and not self.finished else 'Close', css_classes=['flat'])
        close.connect('clicked', lambda *_: self.window.close())
        self.actions.append(close)

    def action(self, title, progress, task, primary=False):
        button = Gtk.Button(label=title, css_classes=['suggested-action','pill'] if primary else ['pill'])
        button.connect('clicked', lambda *_: self.start(progress, task))
        self.actions.append(button)

    def progress(self, text):
        GLib.idle_add(self.status.set_text, text)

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
            except Exception as error:
                result = str(error) or 'Android did not respond. Try Repair Android.'
            GLib.idle_add(self.complete, result)

        threading.Thread(target=work, daemon=True).start()

    def complete(self, result):
        self.busy = False
        self.actions.set_sensitive(True)
        self.spinner.stop()
        self.spinner.set_visible(False)
        if self.launched and not self.opened_file:
            self.window.close()
            return
        self.refresh(result)

    def choose(self, *_):
        def chosen(dialog, result):
            try:
                path = dialog.open_finish(result).get_path()
                if path:
                    self.opened_file = True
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
        if self.requested_package and enabled():
            return self.open_requested()
        return 'Android enabled.' if enabled() else 'Could not verify the Vanilla image.'

    def open_requested(self):
        self.launched = launch(self.requested_package, self.progress)
        return '' if self.launched else 'Android could not find this app. Choose its APK to reinstall it.'

    def verify_tools(self):
        command('pkexec', SETUP, 'verify-tools', timeout=1900)
        return self.review()

    def submit(self):
        message = install(self.staged, self.package_id, self.progress, self.digest, self.min_sdk)
        self.finished = True
        self.launched = launch(self.package_id, self.progress, ready=True)
        return message+' Asked Android to open the app.'

    def reopen(self):
        self.launched = False
        self.launched = launch(self.package_id, self.progress)
        if not self.launched:
            self.finished = False
            self.description.set_visible(True)
            self.notice.set_visible(True)
            return 'The app is no longer installed. Review the APK to install it again.'
        return 'Asked Android to open '+self.package_id+'.'

    def open_android(self):
        session(self.progress)
        self.progress('Opening the Android window…')
        try:
            command(WAYDROID, 'show-full-ui', timeout=35)
        except subprocess.TimeoutExpired:
            raise RuntimeError('The Android display timed out. Try compatibility graphics in Repair Android.')
        return 'Android is running.'

    def repair(self, *_):
        dialog = Adw.AlertDialog(heading='Repair Android?',
            body='Save work first. This stops Android for all users and rebuilds its runtime configuration '
                 'using the installed Vanilla images. Apps and data stay on disk. Administrator approval is required.')
        software = Gtk.CheckButton(label='Use compatibility graphics (slower)')
        config = configparser.ConfigParser(interpolation=None)
        config.read(CONFIG)
        software.set_active(config.get('properties', 'ro.hardware.egl', fallback='') == 'swiftshader')
        dialog.set_extra_child(software)
        dialog.add_response('cancel', 'Cancel')
        dialog.add_response('repair', 'Repair and restart Android')
        dialog.set_default_response('cancel')
        dialog.set_close_response('cancel')

        def confirmed(_, choice):
            if choice != 'repair':
                return
            mode = 'repair-software' if software.get_active() else 'repair'

            def repair_runtime():
                command('pkexec', SETUP, mode, timeout=360)
                return self.open_android()

            self.start('Repairing Android…', repair_runtime)

        dialog.connect('response', confirmed)
        dialog.present(self.window)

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
    if os.geteuid() == 0:
        sys.exit('Open Android apps as a desktop user.')
    if (len(sys.argv) == 3 and sys.argv[1] == '--launch' and len(sys.argv[2]) <= 255
            and re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+', sys.argv[2])):
        sys.exit(Android(package=sys.argv[2]).run([sys.argv[0]]))
    sys.exit(Android().run(sys.argv))
