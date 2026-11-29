#!/usr/bin/python3
"""Native launcher for a staged update and firmware access."""
import json
from pathlib import Path
import subprocess
import sys
import threading
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gio, GLib, Gtk

HELPER = '/usr/libexec/saffroncore-offline-update'


class Update(Adw.Application):
    def __init__(self):
        super().__init__(application_id='org.saffroncore.SystemUpdate', flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.connect('activate', self.activate)
        self.buttons = []

    def activate(self, *_):
        state = json.loads(subprocess.check_output([HELPER, 'status'], text=True))
        seen = Path(GLib.get_user_state_dir()) / 'saffroncore' / 'update-result'
        if '--result' in sys.argv:
            if state['phase'] not in ('complete', 'failed') or (seen.exists() and seen.read_text() == state.get('attempt', '')):
                self.quit(); return
            seen.parent.mkdir(parents=True, exist_ok=True)
            seen.write_text(state.get('attempt', ''))
        self.window = Adw.ApplicationWindow(application=self, title='SaffronCore System Update', default_width=680, default_height=690)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        outer.append(Adw.HeaderBar())
        scroll = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        for side in ('top', 'bottom', 'start', 'end'):
            getattr(content, 'set_margin_' + side)(28)
        title = Gtk.Label(label='SaffronCore Version 1 First Release', xalign=0)
        title.add_css_class('title-1'); content.append(title)
        intro = Gtk.Label(label='USB updates are recommended. Install the update package from USB, then finish from your internal drive. Once prepared, the USB can be removed.', wrap=True, xalign=0)
        content.append(intro)
        self.message = Gtk.Label(label=state['message'], wrap=True, xalign=0, selectable=True)
        self.message.add_css_class('heading'); content.append(self.message)
        hint = Gtk.Label(label='Save your work and connect power first. Your computer will restart, install the update before the desktop loads, then restart again.', wrap=True, xalign=0)
        content.append(hint)
        actions = Gtk.Box(spacing=10)
        actions.append(self.button('Restart & install', 'prepare-reboot', primary=True))
        actions.append(self.button('Prepare for later', 'prepare'))
        content.append(actions)
        tools = Gtk.Box(spacing=10)
        tools.append(self.button('Cancel scheduled update', 'cancel'))
        tools.append(self.button('View update log', 'log'))
        content.append(tools)
        online = Gtk.Button(label='Online updates · experimental')
        online.connect('clicked', lambda *_: subprocess.Popen(['/usr/bin/python3', '/usr/share/saffroncore-recovery-update/online_app.py']))
        content.append(online)
        content.append(Gtk.Label(label='Use at your own risk. SaffronCore is experimental and provided without warranty. To the extent permitted by law, its authors are not responsible for data loss, boot failure or a bricked device. Back up first. OTA updates may not work; USB is recommended.', wrap=True, xalign=0))
        separator = Gtk.Separator(); content.append(separator)
        content.append(Gtk.Label(label='Recovery tools', xalign=0, css_classes=['title-3']))
        content.append(Gtk.Label(label='Firmware settings requests a restart into UEFI setup. It does not flash a BIOS. Hardware report shows the exact Acer model and BIOS version.', wrap=True, xalign=0))
        row = Gtk.Box(spacing=10)
        row.append(self.button('Restart into firmware settings', 'firmware'))
        row.append(self.button('Hardware report', 'hardware', privileged=False))
        content.append(row)
        content.append(Gtk.Label(label='Password rejected? Use the included LOGIN-RECOVERY.txt guide. A password reset is a separate, local operation; this updater never changes passwords automatically.', wrap=True, xalign=0))
        scroll.set_child(content); outer.append(scroll); self.window.set_content(outer)
        self.window.present()

    def button(self, text, action, primary=False, privileged=True):
        button = Gtk.Button(label=text)
        if primary:
            button.add_css_class('suggested-action')
        button.connect('clicked', lambda *_: self.perform(action, privileged))
        self.buttons.append(button)
        return button

    def perform(self, action, privileged):
        for button in self.buttons:
            button.set_sensitive(False)
        self.message.set_text('Waiting for administrator authentication…' if privileged else 'Reading hardware information…')
        def run():
            try:
                args = (['pkexec'] if privileged else []) + [HELPER, action]
                result = subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                output = result.stdout.strip()
                if result.returncode == 126:
                    output = 'Authentication was cancelled.'
                elif result.returncode:
                    output = 'Could not complete this action.\n\n' + output
                GLib.idle_add(self.finished, action, output)
            except Exception as error:
                GLib.idle_add(self.finished, action, str(error))
        threading.Thread(target=run, daemon=True).start()

    def finished(self, action, output):
        for button in self.buttons:
            button.set_sensitive(True)
        if action in ('hardware', 'log'):
            window = Adw.Window(title='Hardware report' if action == 'hardware' else 'Update log', transient_for=self.window, default_width=720, default_height=520)
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            box.append(Adw.HeaderBar())
            view = Gtk.TextView(editable=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
            view.get_buffer().set_text(output)
            scroll = Gtk.ScrolledWindow(vexpand=True); scroll.set_child(view); box.append(scroll)
            copy = Gtk.Button(label='Copy report')
            copy.connect('clicked', lambda *_: window.get_clipboard().set(output))
            box.append(copy); window.set_content(box); window.present()
            self.message.set_text('Report opened. You can select and copy its text.')
        else:
            self.message.set_text(output or 'Action completed.')
        return False


if __name__ == '__main__':
    Update().run([sys.argv[0]])
