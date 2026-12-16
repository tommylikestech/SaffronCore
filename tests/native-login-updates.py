#!/usr/bin/python3
"""Run in an isolated native desktop with the deployed native session package."""
from pathlib import Path
import sys
from unittest.mock import Mock

from gi.repository import Gio, GLib
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.append('/usr/share/saffroncore/native')
from login_updates import LoginUpdates, summary

checker = Mock()
checker.preferences.return_value = {'check_on_login': False}
assert summary(checker) is None
checker.collect.assert_not_called()
checker.preferences.side_effect = [{}, {'check_on_login': False}, {}, {'channel': 'testing'}]
checker.collect.return_value = {'release': 'new', 'packages': ['a']}
assert summary(checker) is None
assert summary(checker) is None
checker.preferences.side_effect = None
checker.preferences.return_value = {}
assert summary(checker) == ['new', 1]
checker.collect.return_value = {'release': None, 'packages': []}
assert summary(checker) is None

app = Gio.Application(application_id='org.saffroncore.QA.LoginCheck')
assert app.register()
launched = []
locked = True
check = LoginUpdates(app, lambda callback: None if locked else callback(), launched.append)
assert check.timer
def review(page):
    app.activate_action('review-updates', GLib.Variant('s', page))

check.show('new', 2)
review('updates')
assert not launched
locked = False
review('reboot')
review('packages')
assert not launched
review('updates')
review('updates')
check.show(None, 1)
review('later')
review('packages')
assert launched == [['/usr/bin/saffroncore-system-update', '--online']]
check.show(None, 1)
review('packages')
assert launched[-1] == ['/usr/bin/saffroncore-system-update', '--packages']
check.close()
assert not app.has_action('review-updates') and check.timer == 0
print('PASS: opt-out, channel changes, empty results, lock guard, Later, duplicate and review-only actions')
