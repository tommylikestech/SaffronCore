#!/usr/bin/python3
"""A small local .deb installer; metadata inspection never installs software."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gio, GLib, Gtk
from saffron_ui import apply as apply_interface
from local_package import copy_package, inspect_package, package_plan, plan_hash


class Installer(Adw.Application):
    def __init__(self):
        super().__init__(application_id='org.saffroncore.PackageInstaller', flags=Gio.ApplicationFlags.HANDLES_OPEN)
        self.connect('open', self.open_files)
        self.connect('activate', self.activate)
        self.connect('shutdown', self.cleanup)
        self.window = None
        self.busy = False
        self.temporary = None
        self.plan = None

    def activate(self, *_):
        if self.window:
            self.window.present()
            return
        self.window = Adw.ApplicationWindow(application=self, title='SaffronCore Package Installer', default_width=520, default_height=410)
        apply_interface(self.window)
        self.window.connect('close-request', lambda *_: self.busy)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        outer.append(Adw.HeaderBar())
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        for side in ('top', 'bottom', 'start', 'end'):
            getattr(content, 'set_margin_' + side)(24)
        self.title = Gtk.Label(label='Install a Debian package', wrap=True, xalign=0)
        self.title.add_css_class('title-1')
        content.append(self.title)
        self.details = Gtk.Label(label='Open a .deb file to inspect it.', wrap=True, xalign=0, selectable=True)
        content.append(self.details)
        self.status = Gtk.Label(label='', wrap=True, xalign=0, selectable=True)
        content.append(self.status)
        notice = Gtk.Label(label='Only install packages from sources you trust. A package can run scripts with administrator privileges.', wrap=True, xalign=0)
        notice.add_css_class('dim-label')
        content.append(notice)
        self.spinner = Gtk.Spinner()
        content.append(self.spinner)
        self.install_button = Gtk.Button(label='Install package', sensitive=False)
        self.install_button.add_css_class('suggested-action')
        self.install_button.connect('clicked', self.install)
        content.append(self.install_button)
        self.updates_button = Gtk.Button(label='Open System Update', visible=False)
        self.updates_button.connect('clicked', lambda *_: subprocess.Popen(['saffroncore-system-update']))
        content.append(self.updates_button)
        outer.append(content)
        self.window.set_content(outer)
        self.window.present()

    def cleanup(self, *_):
        if self.temporary:
            self.temporary.cleanup()
            self.temporary = None

    def work(self, message, task, complete):
        self.busy = True
        self.install_button.set_sensitive(False)
        self.status.set_text(message)
        self.spinner.start()
        def worker():
            try:
                result, error = task(), None
            except Exception as exception:
                result, error = None, str(exception)
            GLib.idle_add(finished, result, error)
        def finished(result, error):
            self.busy = False
            self.spinner.stop()
            if error:
                self.status.set_text(error)
            else:
                complete(result)
            return False
        threading.Thread(target=worker, daemon=True).start()

    def open_files(self, _, files, count, hint):
        self.activate()
        if self.busy:
            return
        self.plan = None
        self.install_button.set_sensitive(False)
        self.install_button.set_label('Install package')
        if count != 1 or not files[0].is_native():
            self.status.set_text('Download one .deb file to this computer, then open it.')
            return
        self.cleanup()
        self.updates_button.set_visible(False)
        source = files[0].get_path()
        self.title.set_text(Path(source).name)
        self.details.set_text('Reading package information…')
        def inspect():
            self.temporary = tempfile.TemporaryDirectory(prefix='saffroncore-package-preview-')
            self.path = Path(self.temporary.name) / 'package.deb'
            fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            try:
                self.digest = copy_package(fd, self.path)
            finally:
                os.close(fd)
            metadata = inspect_package(self.path)
            self.plan = package_plan(self.path)
            return metadata
        self.work('Checking package and dependencies…', inspect, self.ready)

    def ready(self, metadata):
        self.metadata = metadata
        self.title.set_text(metadata['name'])
        self.details.set_text(metadata['version'] + ' · ' + metadata['architecture'] + '\n' + metadata['description'])
        names = [item['name'] for item in self.plan]
        listed = ', '.join(names[:12]) + (f' and {len(names)-12} more' if len(names) > 12 else '')
        self.status.set_text('Installation plan: ' + listed + '.\nAdministrator authentication is required. Your computer will not restart automatically.')
        self.install_button.set_sensitive(True)

    def install(self, *_):
        if self.busy or not self.plan:
            return
        def task():
            result = subprocess.run(['pkexec', '/usr/libexec/saffroncore-package-install', str(self.path), self.digest, plan_hash(self.plan)],
                                    text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if result.returncode == 126:
                raise RuntimeError('Authentication was cancelled. Open the package again when ready.')
            if result.returncode:
                raise RuntimeError(result.stdout.strip() or 'Installation stopped. Check administrator authentication and retry.')
            return json.loads(result.stdout)
        def complete(result):
            self.status.set_text(result['installed'] + ' ' + result['version'] + ' was installed successfully.')
            self.install_button.set_label('Installed')
            self.updates_button.set_visible(result['installed'] == 'saffroncore-recovery-update')
            self.cleanup()
        self.work('Authenticating and installing the reviewed package…', task, complete)


if __name__ == '__main__':
    import sys
    Installer().run(sys.argv)
