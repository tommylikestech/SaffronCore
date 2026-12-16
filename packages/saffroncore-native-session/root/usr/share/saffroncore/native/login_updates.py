"""Read-only native login check. The shell owns actions after the worker exits."""
import json
import logging
from pathlib import Path
import sys

from gi.repository import Gio, GLib

WORKER = Path('/usr/share/saffroncore-recovery-update')
NOTICE = 'login-updates'


def summary(checker):
    saved = checker.preferences()
    channel = saved.get('channel', 'stable')
    if not saved.get('check_on_login', True):
        return None
    result = checker.collect(saved)
    current = checker.preferences()
    if not current.get('check_on_login', True) or current.get('channel', 'stable') != channel:
        return None
    if result['release'] or result['packages']:
        return [result['release'], len(result['packages'])]
    return None


class LoginUpdates:
    def __init__(self, app, unlocked, launch):
        self.app, self.unlocked, self.launch = app, unlocked, launch
        self.timer = 0
        self.worker = None
        self.target = None
        self.action = Gio.SimpleAction.new('review-updates', GLib.VariantType.new('s'))
        self.action.connect('activate', self.review)
        app.add_action(self.action)
        if 'boot=live' not in Path('/proc/cmdline').read_text().split() and (WORKER / 'update_notifier.py').is_file():
            self.timer = GLib.timeout_add_seconds(45, self.check)

    def check(self):
        self.timer = 0
        try:
            self.worker = Gio.Subprocess.new(['/usr/bin/python3', '-I', __file__],
                                             Gio.SubprocessFlags.STDOUT_PIPE)
            self.worker.communicate_utf8_async(None, None, self.finished)
            self.timer = GLib.timeout_add_seconds(90, self.expire)
        except GLib.Error:
            logging.exception('Could not start the login update check')
        return GLib.SOURCE_REMOVE

    def expire(self):
        self.timer = 0
        self.worker.force_exit()
        self.worker = None
        return GLib.SOURCE_REMOVE

    def finished(self, worker, result):
        try:
            _, output, _ = worker.communicate_utf8_finish(result)
            if worker is not self.worker or not worker.get_successful():
                return
            data = json.loads(output)
            if data:
                self.show(*data)
        except (GLib.Error, ValueError, TypeError):
            logging.exception('Login update check failed')
        finally:
            if worker is self.worker:
                self.worker = None
                if self.timer:
                    GLib.source_remove(self.timer)
                    self.timer = 0

    def show(self, release, count):
        self.target = 'updates' if release else 'packages'
        lines = []
        if release:
            lines.append(f'SaffronCore {release} is available.')
        if count:
            lines.append(f'{count} package update' + (' is available.' if count == 1 else 's are available.'))
        notice = Gio.Notification.new('Updates for your SaffronCore')
        notice.set_body(' '.join(lines))
        notice.set_icon(Gio.ThemedIcon.new('saffroncore-update'))
        page = GLib.Variant('s', self.target)
        notice.set_default_action_and_target('app.review-updates', page)
        notice.add_button_with_target('Review updates', 'app.review-updates', page)
        notice.add_button_with_target('Later', 'app.review-updates', GLib.Variant('s', 'later'))
        self.app.send_notification(NOTICE, notice)

    def review(self, _action, parameter):
        page = parameter.get_string()
        if not self.target or page not in ('later', self.target):
            return
        self.unlocked(lambda: self.open_page(page))

    def open_page(self, page):
        if not self.target or page not in ('later', self.target):
            return
        self.target = None
        self.app.withdraw_notification(NOTICE)
        if page != 'later':
            self.launch(['/usr/bin/saffroncore-system-update', '--online' if page == 'updates' else '--packages'])

    def close(self):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
        if self.worker:
            self.worker.force_exit()
            self.worker = None
        if self.target:
            self.app.withdraw_notification(NOTICE)
            self.target = None
        self.app.remove_action(self.action.get_name())


if __name__ == '__main__':
    sys.path.insert(0, str(WORKER))
    import update_notifier
    print(json.dumps(summary(update_notifier)))
