#!/usr/bin/python3
"""Private testing UI; credentials stay in this process's memory."""
from pathlib import Path
import subprocess
import sys
import threading
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gio, GLib, Gtk
from online import check, download


class Online(Adw.Application):
    def __init__(self):
        super().__init__(application_id='org.saffron.OnlineUpdate', flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.connect('activate', self.activate)
        self.buttons = []

    def activate(self, *_):
        window = Adw.ApplicationWindow(application=self, title='Online updates · experimental', default_width=620, default_height=630)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.append(Adw.HeaderBar())
        scroll = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        for side in ('top', 'bottom', 'start', 'end'):
            getattr(content, 'set_margin_' + side)(28)
        content.append(Gtk.Label(label='Try it here first', xalign=0, css_classes=['title-1']))
        content.append(Gtk.Label(label='Testing has its own signed feed. Stable users do not receive testing builds. This repository is private, so only accounts with access can download. USB updates are recommended; OTA may not work.', wrap=True, xalign=0))
        self.channel = Gtk.DropDown.new_from_strings(['Testing', 'Stable'])
        content.append(self.channel)
        content.append(Gtk.Label(label='Private GitHub token · Contents: read for this repository', wrap=True, xalign=0))
        self.token = Gtk.PasswordEntry(show_peek_icon=True)
        content.append(self.token)
        content.append(Gtk.Label(label='Kept in memory only. Sent only to api.github.com. Never saved in settings, logs or the downloaded update.', wrap=True, xalign=0, css_classes=['caption']))
        self.message = Gtk.Label(label='Check for an update when you are ready.', wrap=True, xalign=0, selectable=True)
        content.append(self.message)
        for title, action in [('Check for update', 'check'), ('Download verified update', 'download'), ('Install & prepare restart', 'install')]:
            button = Gtk.Button(label=title)
            button.connect('clicked', lambda _, a=action: self.start(a))
            self.buttons.append(button); content.append(button)
        self.buttons[-1].set_sensitive(False)
        self.channel.connect('notify::selected', lambda *_: self.buttons[-1].set_sensitive(False))
        content.append(Gtk.Label(label='Use at your own risk. No warranty. Back up and connect power first. Installing prepares an offline update; save your work and restart manually to finish.', wrap=True, xalign=0))
        scroll.set_child(content); box.append(scroll); window.set_content(box); window.present()

    def start(self, action):
        channel = ['testing', 'stable'][self.channel.get_selected()]
        token = self.token.get_text().strip()
        destination = Path(GLib.get_user_cache_dir()) / 'saffron-update' / channel
        for widget in self.buttons + [self.channel, self.token]:
            widget.set_sensitive(False)
        self.message.set_text('Working…' if action != 'install' else 'Waiting for administrator authentication…')
        def work():
            okay = False
            try:
                if action == 'install':
                    result = subprocess.run(['pkexec', '/usr/libexec/saffron-online-install', str(destination)], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                    message = result.stdout.strip() or ('Authentication cancelled.' if result.returncode else 'Prepared. Save your work and restart.')
                else:
                    meta = download(channel, token, destination) if action == 'download' else check(channel, token)[0]
                    current = subprocess.check_output(['dpkg-query', '-W', '-f=${Version}', 'saffron-recovery-update'], text=True).strip()
                    newer = subprocess.run(['dpkg', '--compare-versions', meta['version'], 'gt', current]).returncode == 0
                    message = (('Download verified. Ready to install.' if action == 'download' else 'An update is available.') if newer else 'You already have this version or a newer one.') + '\nChannel: ' + channel + '\nPackage: ' + meta['version']
                    okay = newer and action == 'download'
                GLib.idle_add(self.finish, message, okay)
            except Exception as error:
                GLib.idle_add(self.finish, str(error), False)
        threading.Thread(target=work, daemon=True).start()

    def finish(self, message, downloaded):
        self.message.set_text(message)
        for widget in self.buttons + [self.channel, self.token]:
            widget.set_sensitive(True)
        self.buttons[-1].set_sensitive(downloaded)
        return False


if __name__ == '__main__':
    Online().run([sys.argv[0]])
