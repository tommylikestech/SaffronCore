#!/usr/bin/python3
"""Native release-list and Debian package updater."""
from pathlib import Path
import json
import os
import subprocess
import sys
import threading
import tempfile
import urllib.parse
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gio, GLib, Gtk
from online import check, download, feed_url, newer, verify_catalog, https_url


class Online(Adw.Application):
    def __init__(self):
        super().__init__(application_id='org.saffroncore.OnlineUpdate', flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.connect('activate', self.activate)
        self.widgets = []
        self.busy = False
        self.settings = Path(GLib.get_user_config_dir()) / 'saffroncore-updates' / 'settings.json'

    def activate(self, *_):
        try:
            settings = json.loads(self.settings.read_text())
            if not isinstance(settings, dict):
                settings = {}
        except (OSError, ValueError):
            settings = {}
        window = Adw.ApplicationWindow(application=self, title='SaffronCore Version 1 First Release · Updates', default_width=660, default_height=720)
        window.connect('close-request', lambda *_: self.busy)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.append(Adw.HeaderBar())
        scroll = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        for side in ('top', 'bottom', 'start', 'end'):
            getattr(content, 'set_margin_' + side)(28)
        def label(text, **kwargs):
            widget = Gtk.Label(label=text, wrap=True, xalign=0, **kwargs)
            content.append(widget)
            return widget
        label('Keep SaffronCore up to date', css_classes=['title-1'])
        label('One update action checks the signed release list and updates your Debian packages. USB is recommended for SaffronCore builds; online updates are experimental and may not work.')
        self.channel = Gtk.DropDown.new_from_strings(['Testing', 'Stable'])
        self.channel.set_selected(1 if settings.get('channel') == 'stable' else 0)
        content.append(self.channel)
        label('Testing stays separate from Stable. A testing release is never promoted automatically.', css_classes=['caption'])
        label('HTTPS release list · releases.txt')
        self.url = Gtk.Entry(placeholder_text='https://your-update-host/releases.txt', text=str(settings.get('url', feed_url())))
        content.append(self.url)
        label('Private host token · GitHub: repository Contents read access')
        self.token = Gtk.PasswordEntry(show_peek_icon=True)
        content.append(self.token)
        label('Kept in memory only, sent only to the release-list host. No GitHub API requests.', css_classes=['caption'])
        self.message = label('Choose a release list, or update Debian packages on their own.', selectable=True)
        self.widgets = [self.channel, self.url, self.token]
        for title, action in [('Check SaffronCore releases', 'check'), ('Update SaffronCore & Debian packages', 'update'), ('Update Debian packages only', 'packages')]:
            button = Gtk.Button(label=title)
            if action == 'update':
                button.add_css_class('suggested-action')
            button.connect('clicked', lambda _, a=action: self.start(a))
            self.widgets.append(button); content.append(button)
        label('Save your work and connect power first. Debian packages update now; a new SaffronCore desktop installs after you restart. Administrator authentication is required. Use at your own risk; no warranty.', css_classes=['caption'])
        scroll.set_child(content); box.append(scroll); window.set_content(box); window.present()

    def start(self, action):
        channel = ['testing', 'stable'][self.channel.get_selected()]
        token, url = self.token.get_text().strip(), self.url.get_text().strip()
        destination = Path(GLib.get_user_cache_dir()) / 'saffroncore-update' / channel
        self.busy = True
        for widget in self.widgets:
            widget.set_sensitive(False)
        self.message.set_text('Checking releases…' if action == 'check' else 'Checking and updating… Authentication may be requested. Package updates can take several minutes; keep this window open.')
        def work():
            try:
                if action != 'packages':
                    https_url(url)
                    # Query strings can contain secrets; keep those URLs in memory only.
                    if not urllib.parse.urlsplit(url).query:
                        self.settings.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                        fd, name = tempfile.mkstemp(dir=self.settings.parent)
                        with os.fdopen(fd, 'w') as output:
                            json.dump({'url': url, 'channel': channel}, output)
                        os.replace(name, self.settings)
                argument = '--packages-only'
                if action != 'packages':
                    meta, data = check(channel, token, url)
                    current = subprocess.check_output(['dpkg-query', '-W', '-f=${Version}', 'saffroncore-recovery-update'], text=True).strip()
                    available = meta is not None and newer(meta['version'], current)
                    if action == 'check':
                        history = verify_catalog(data)['releases']
                        rows = [r for r in history if r['channel'] == channel]
                        message = ('SaffronCore ' + meta['version'] + ' is available.' if available else 'SaffronCore is current for this channel.')
                        message += '\nDebian package updates are checked when you choose Update.\nRelease history (' + channel + '):\n'
                        message += '\n'.join(r['version'] + ' · ' + r['status'] for r in rows) or 'No releases yet.'
                        GLib.idle_add(self.finish, message)
                        return
                    if available:
                        download(channel, token, destination, url)
                        argument = str(destination)
                result = subprocess.run(['pkexec', '/usr/libexec/saffroncore-online-install', argument],
                                        text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                message = result.stdout.strip() or ('Authentication cancelled.' if result.returncode else 'Update finished.')
                GLib.idle_add(self.finish, message)
            except Exception as error:
                GLib.idle_add(self.finish, str(error) + '\nNo automatic fallback was used. You can still choose Debian packages only or use USB.')
        threading.Thread(target=work, daemon=True).start()

    def finish(self, message):
        self.busy = False
        self.message.set_text(message)
        for widget in self.widgets:
            widget.set_sensitive(True)
        return False


if __name__ == '__main__':
    Online().run([sys.argv[0]])
