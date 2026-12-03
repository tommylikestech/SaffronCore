"""Unprivileged login check. Never downloads, installs, prepares or restarts updates."""
import json
import os
from pathlib import Path
import subprocess
import sys
import threading

from gi.repository import Gio, GLib
from online import check, feed_url, newer


def preferences():
    path = Path(GLib.get_user_config_dir()) / 'saffroncore-updates/settings.json'
    try:
        value = json.loads(path.read_text())
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def collect(saved):
    result = {'release': None, 'packages': [], 'errors': []}
    try:
        current = subprocess.check_output(['dpkg-query', '-W', '-f=${Version}', 'saffroncore-desktop'], text=True, timeout=10).strip()
        meta, _ = check(saved.get('channel', 'stable'), url=saved.get('url') or feed_url())
        if meta and newer(meta['version'], current):
            result['release'] = meta['version']
    except Exception as error:
        result['errors'].append('Release check: ' + str(error))
    try:
        # APT's existing daily timer refreshes signed metadata. Do not prompt for
        # administrator access at login; the Updates page performs a fresh check.
        plan = subprocess.check_output(['apt-get', '--simulate', '--with-new-pkgs', '--no-remove', 'upgrade'],
            text=True, stderr=subprocess.PIPE, timeout=30, env=dict(os.environ, LC_ALL='C'))
        result['packages'] = sorted(line.split()[1] for line in plan.splitlines()
                                    if line.startswith('Inst ') and not line.split()[1].startswith('saffroncore-'))
    except Exception as error:
        result['errors'].append('Package check: ' + str(error))
    return result


class UpdateNotifier(Gio.Application):
    def __init__(self):
        super().__init__(application_id='org.saffroncore.UpdateNotifier', flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.set_inactivity_timeout(10000)
        self.connect('command-line', self.command_line)
        review = Gio.SimpleAction.new('review', GLib.VariantType.new('s'))
        review.connect('activate', self.review)
        self.add_action(review)
        later = Gio.SimpleAction.new('later', None)
        later.connect('activate', lambda *_: self.withdraw_notification('updates'))
        self.add_action(later)
        self.pending = False

    def review(self, _action, target):
        page = target.get_string()
        if page not in ('updates', 'packages'):
            return
        subprocess.Popen(['/usr/bin/saffroncore-system-update', '--packages' if page == 'packages' else '--online'], start_new_session=True)
        self.withdraw_notification('updates')

    def command_line(self, _app, command):
        if '--check' not in command.get_arguments():
            self.review(None, GLib.Variant('s', 'updates'))
            return 0
        if Path('/usr/share/saffroncore/internal-alpha').exists():
            return 0
        if self.pending or 'boot=live' in Path('/proc/cmdline').read_text().split():
            return 0
        if not preferences().get('check_on_login', True):
            self.withdraw_notification('updates')
            return 0
        self.pending = True
        self.hold()
        GLib.timeout_add_seconds(45, self.start_check)
        return 0

    def start_check(self):
        saved = preferences()
        if not saved.get('check_on_login', True):
            self.release()
            return False
        def worker():
            result = collect(saved)
            GLib.idle_add(self.finish, result)
        threading.Thread(target=worker, daemon=True).start()
        return False

    def finish(self, result):
        try:
            if not preferences().get('check_on_login', True):
                return False
            release, packages = result['release'], result['packages']
            if not release and not packages:
                if not result['errors']:
                    self.withdraw_notification('updates')
                return False
            notice = Gio.Notification.new('Updates for your SaffronCore')
            details = []
            if release:
                details.append('SaffronCore ' + release + ' is available.')
            if packages:
                count = len(packages)
                details.append(f'{count} app and system update' + (' appears' if count == 1 else 's appear') + ' in the latest downloaded package list.')
            details.append('Review when you’re ready. Nothing has been installed.')
            notice.set_body(' '.join(details))
            notice.set_icon(Gio.ThemedIcon.new('saffroncore-update'))
            notice.set_priority(Gio.NotificationPriority.NORMAL)
            target = GLib.Variant('s', 'updates' if release else 'packages')
            notice.set_default_action_and_target('app.review', target)
            notice.add_button_with_target('Review updates', 'app.review', target)
            notice.add_button('Later', 'app.later')
            self.send_notification('updates', notice)
        finally:
            self.release()
        return False


if __name__ == '__main__':
    UpdateNotifier().run(sys.argv)
