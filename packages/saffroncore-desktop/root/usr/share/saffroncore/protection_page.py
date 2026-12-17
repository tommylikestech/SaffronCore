"""Optional protections embedded in Home → Security."""
from itertools import islice
from pathlib import Path
import subprocess
import threading
import unicodedata

from gi.repository import Adw, Gio, GLib, Gtk, Pango
import file_protection as files


def unit(action, *options):
    return subprocess.run(['/usr/bin/systemctl', '--user', action, *options, files.UNIT],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30).returncode == 0


def setup(tool):
    code = subprocess.run(['/usr/bin/pkexec', '/usr/libexec/saffroncore-protection-setup', tool],
                          stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode
    if code in (126, 127):
        raise ValueError('Administrator approval was cancelled or unavailable.')
    if code or not files.available(tool):
        raise ValueError('Installation failed. Check your connection and package sources, then try again.')
    if tool == 'downloads':
        return 'Tools installed. Choose Turn on to start checking downloads.'
    return 'Tools installed. Create your Vault when ready.'


def toggle(enable):
    if enable:
        files.private(files.HOLD)
        files.downloads()
    if not unit('enable' if enable else 'disable', '--now') or unit('is-active') != enable:
        raise ValueError('Could not change File Check. Refresh and check the service status.')
    return 'New downloads will be checked.' if enable else 'File Check is off. Held files stay private.'


def display_name(name):
    # Prevent bidi controls, newlines and other format characters from disguising names.
    return ''.join('�' if unicodedata.category(c).startswith('C') else c for c in name)


def status(limit):
    active = unit('is-active')
    enabled = unit('is-enabled')
    held = list(islice(files.items(), limit + 1))
    return (active, enabled, files.available('downloads'), files.definitions_ready(), held,
            files.available('vault'), (files.VAULT/'gocryptfs.conf').is_file(), files.vault_mounted())


REASONS = {
    'flagged': 'Possible malware detected. Keeping this file could harm your computer.',
    'database': 'Unchecked. Definitions are missing or more than seven days old.',
    'large': 'Unchecked. This file exceeds the 1 GiB local scan limit.',
    'limited': 'Incomplete scan. The file is encrypted or exceeds a scanner limit.',
    'error': 'Unchecked. A scan or a move failed. Check your security tools and free space.',
    'changed': 'This file changed during review. It remains isolated.',
    'waiting': 'Waiting for a local scan.',
}


class Protection:
    def __init__(self, home, page):
        self.home = home
        self.page = page
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        page.append(self.box)
        self.busy = self.pending = self.closed = False
        self.queued_action = None
        self.limit = 6
        self.monitors = []
        self.timer = 0
        self.message = ''
        self.open_requested = False
        self.vault_requested = False
        self.box.append(self.text('Checking File Check and Vault…'))
        self.page.connect('map', lambda *_: self.refresh())

    def cleanup(self):
        self.closed = True
        self.unwatch()

    def unwatch(self):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
        for monitor in self.monitors:
            monitor.cancel()
        self.monitors.clear()

    def watch(self):
        self.unwatch()
        for path in (files.HOLD, files.DATABASE, Path('/proc/self/mountinfo')):
            if not path.exists():
                continue
            try:
                target = Gio.File.new_for_path(str(path))
                monitor = target.monitor(Gio.FileMonitorFlags.NONE, None)
                monitor.connect('changed', self.changed)
                self.monitors.append(monitor)
            except GLib.Error:
                pass

    def changed(self, *_):
        if not self.timer and self.page.get_mapped():
            self.timer = GLib.timeout_add(350, self.redraw)

    def redraw(self):
        self.timer = 0
        self.refresh()
        return False

    def text(self, text, style='subtitle'):
        item = Gtk.Label(label=text, xalign=0, wrap=True, hexpand=True)
        item.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        item.add_css_class(style)
        return item

    def card(self, icon, title, detail):
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        body.add_css_class('card')
        head = Gtk.Box(spacing=10)
        head.append(Gtk.Image.new_from_icon_name(icon))
        head.append(self.text(title, 'card-heading'))
        body.append(head)
        body.append(self.text(detail))
        self.box.append(body)
        return body

    def actions(self, parent, *buttons):
        row = Gtk.Box(spacing=10)
        for name, handler in buttons:
            row.append(self.home.button(name, handler))
        parent.append(row)

    def refresh(self, task=None):
        if self.closed:
            return
        if self.busy:
            if task and self.queued_action is None:
                self.queued_action = task
                self.box.set_sensitive(False)
            self.pending = True
            return
        self.busy = True
        if task:
            self.box.set_sensitive(False)
            self.home.hold()

        def collect():
            error = ''
            result = None
            if task:
                try:
                    result = task()
                except ValueError as exc:
                    error = str(exc)
                except (OSError, subprocess.SubprocessError, GLib.Error):
                    error = 'The operation failed. Check the file, permissions and available space.'
            try:
                facts = status(self.limit)
            except (ValueError, OSError, subprocess.SubprocessError):
                facts = None
            GLib.idle_add(self.render, facts, bool(task), result, error)

        threading.Thread(target=collect, daemon=True).start()

    def render(self, facts, acted, result, error):
        if acted:
            self.home.release()
        self.busy = False
        if self.closed:
            return False
        if acted:
            self.message = error or result or ''
        self.box.set_sensitive(True)
        while child := self.box.get_first_child():
            self.box.remove(child)
        if self.message:
            self.box.append(self.text(self.message, 'card-heading'))
        if not facts:
            self.box.append(self.text('Could not read protection status.'))
        else:
            self.show(*facts)
        self.actions(self.box, ('Refresh protection status', self.refresh))
        self.watch()
        if self.pending:
            self.pending = False
            action, self.queued_action = self.queued_action, None
            self.refresh(action)
        elif facts and self.vault_requested and self.page.get_mapped():
            self.vault_requested = False
            if facts[-1]:
                self.open_folder()
            elif facts[-3]:
                self.password(facts[-2])
            else:
                self.home.notify('Install the Vault tools in Security to get started.')
        if acted and self.open_requested:
            self.open_requested = False
            if not error and facts and facts[-1]:
                self.open_folder()
        return False

    def show(self, active, enabled, tools, ready, held, vault_tools, created, unlocked):
        state = 'On' if active else 'Stopped' if enabled else 'Off'
        detail = 'Checks new files saved directly to Downloads. Files are held privately during the local scan.'
        if active:
            detail = ('Files return to Downloads automatically when the scan finds no threats.'
                      if ready else 'Waiting for current ClamAV definitions. New files will be held as unchecked.')
        elif enabled:
            detail = 'File Check stopped. Try turning it on again or turn it off to cancel automatic startup.'
        card = self.card('security-high-symbolic', 'File Check  ·  ' + state,
                         detail + ' Files up to 1 GiB are scanned locally. No files are uploaded.')
        if not tools:
            self.actions(card, ('Install tools…', lambda: self.install('downloads')))
        if tools and not active:
            self.actions(card, ('Turn on…', self.opt_in))
        if active or enabled:
            self.actions(card, ('Turn off', lambda: self.refresh(lambda: toggle(False))))
        if tools:
            card.append(self.text('ClamAV definitions available' if ready else
                                  'Definitions unavailable or stale. Check your internet connection and FreshClam.'))
        name = 'Unlocked' if unlocked else 'Locked' if created else 'Not set up'
        vault = self.card('folder-locked-symbolic', 'Vault  ·  ' + name,
            'Open SaffronCore Vault in Files. Close open files before locking. Idle lock runs after 15 minutes.'
            if unlocked else 'Unlock to open your encrypted folder in Files. You can also find Vault in App Library.'
            if created else 'Create an encrypted folder. Keep your passphrase and a separate backup.')
        if unlocked:
            self.actions(vault, ('Open Vault folder', self.open_folder),
                         ('Lock', lambda: self.refresh(self.lock)))
        elif not vault_tools:
            self.actions(vault, ('Install tools…', lambda: self.install('vault')))
        else:
            self.actions(vault, ('Unlock & open…' if created else 'Create Vault…', lambda: self.password(created)))
        if held:
            review = self.card('folder-download-symbolic', 'Held for review',
                               'Check a file before returning it to Downloads.')
            for key, record in held[:self.limit]:
                self.item(review, key, record, active)
            if len(held) > self.limit:
                self.actions(review, ('Show more', self.more))

    def more(self):
        self.limit += 6
        self.refresh()

    def item(self, card, key, record, active):
        name = display_name(record['name'])
        state = record['state']
        card.append(self.text(name, 'card-heading'))
        reason = REASONS.get(state, REASONS['error'])
        identity = record.get('identity') or []
        eligible = len(identity) == 5 and isinstance(identity[2], int) and 0 < identity[2] <= files.MAX_SIZE
        if eligible and state == 'large':
            reason = 'This file was over the previous size limit. Turn on File Check to scan it.' if not active else 'This file can now be scanned locally.'
        if state == 'waiting' and not active:
            reason = 'Scan paused. Turn on File Check to resume.'
        card.append(self.text(reason))
        if state == 'waiting' and active:
            return

        def ask(keep):
            action = 'Keep anyway' if keep else 'Delete permanently'
            description = ('Return this file to Downloads without opening it? It may be unsafe.'
                           if keep else 'Delete this held file permanently? This cannot be undone.')

            def confirm():
                saved = files.decision(key, record['token'], 'keep' if keep else 'delete')
                return ('Returned to Downloads as ' + display_name(saved.name)) if saved else 'Held file deleted.'

            self.confirm(action + '?', name + '\n\n' + reason + '\n\n' + description, action, confirm, True)

        if eligible and active and state in files.RETRYABLE:
            self.actions(card, ('Scan now', lambda: self.refresh(lambda: self.rescan(key, record['token']))))
        options = [('Delete…', lambda: ask(False))]
        if state != 'changed':
            options.append(('Keep anyway…', lambda: ask(True)))
        self.actions(card, *options)

    @staticmethod
    def rescan(key, token):
        # Address only the already running opt-in service. Never start it
        # implicitly or scan in the UI process.
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        try:
            bus.call_sync('org.saffroncore.FileCheck', '/org/saffroncore/FileCheck',
                          'org.gtk.Actions', 'Activate',
                          GLib.Variant('(sava{sv})', ('rescan', [GLib.Variant('(ss)', (key, token))], {})),
                          None, Gio.DBusCallFlags.NO_AUTO_START, 4000, None)
        except GLib.Error as exc:
            raise ValueError('Could not queue the scan. Restart File Check and try again.') from exc
        return 'Scan requested. Files with no detections return to Downloads.'

    def confirm(self, title, body, action, task, danger=False):
        dialog = Adw.AlertDialog(heading=title, body=body, body_use_markup=False)
        dialog.add_response('cancel', 'Cancel')
        dialog.add_response('accept', action)
        dialog.set_default_response('cancel')
        dialog.set_close_response('cancel')
        dialog.set_response_appearance('accept', Adw.ResponseAppearance.DESTRUCTIVE if danger
                                       else Adw.ResponseAppearance.SUGGESTED)
        dialog.connect('response', lambda _, response: self.refresh(task) if response == 'accept' else None)
        dialog.present(self.home.window)

    def install(self, tool):
        description = ('Install ClamAV, its definition updater and Bubblewrap from your configured APT sources. '
            'Definitions update in the background. File Check stays off until you turn it on.'
            if tool == 'downloads' else 'Install gocryptfs and FUSE from your configured APT sources. '
            'You choose a separate passphrase when creating the encrypted folder.')
        self.confirm('Install optional tools?', description + '\n\nRequires internet and administrator approval.',
                     'Install', lambda: setup(tool))

    def opt_in(self):
        self.confirm('Turn on File Check?',
            'While signed in, move new Downloads into private storage for a local scan. Files with no detections return automatically. You decide what to do with flagged or unchecked files.\n\n'
            'Checking starts after a file is saved. Avoid opening downloads before review. Files over 1 GiB need manual review. Files stay on this device. Large scans can use extra memory and take several minutes.',
            'Turn on', lambda: toggle(True))

    def password(self, created):
        dialog = Adw.AlertDialog(heading='Unlock Vault' if created else 'Create Vault',
            body='Enter your separate Vault passphrase.' if created else
            'Choose at least 12 characters. A forgotten passphrase cannot be reset. Only files put in Vault are encrypted.')
        fields = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        first = Gtk.PasswordEntry(placeholder_text='Vault passphrase', show_peek_icon=True)
        second = Gtk.PasswordEntry(placeholder_text='Repeat passphrase', show_peek_icon=True)
        fields.append(first)
        if not created:
            fields.append(second)
        dialog.set_extra_child(fields)
        dialog.add_response('cancel', 'Cancel')
        dialog.add_response('ok', 'Unlock' if created else 'Create')
        dialog.set_close_response('cancel')
        dialog.set_default_response('ok')
        dialog.set_response_appearance('ok', Adw.ResponseAppearance.SUGGESTED)

        def validate(*_):
            secret = first.get_text()
            dialog.set_response_enabled('ok', bool(secret) and
                (created or (len(secret.strip()) >= 12 and secret == second.get_text())))

        def submit(_, response):
            secret = first.get_text()
            first.set_text('')
            second.set_text('')
            if response != 'ok':
                return

            def open_vault():
                if not created:
                    files.vault('create', secret)
                files.vault('unlock', secret)
                return 'Vault unlocked. Files placed in the Vault folder are encrypted.'

            self.open_requested = True
            self.refresh(open_vault)

        for field in (first, second):
            field.connect('changed', validate)
        validate()
        dialog.connect('response', submit)
        dialog.present(self.home.window)
        first.grab_focus()

    def open_folder(self):
        if not files.vault_mounted():
            self.home.notify('Vault is locked. Unlock it to open the folder.')
            self.refresh()
            return
        def opened(_source, result):
            try:
                Gio.AppInfo.launch_default_for_uri_finish(result)
            except GLib.Error:
                self.home.notify('Could not open Vault. Check your default file manager and try again.')
        Gio.AppInfo.launch_default_for_uri_async(files.PLAIN.as_uri(), None, None, opened)

    @staticmethod
    def lock():
        files.vault('lock')
        return 'Vault locked.'
