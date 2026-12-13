"""Tie desktop services to the real graphical login, without stopping other logins.

SaffronCore Project, 2026. GPL-3.0-or-later.
Portals are shared on the user's bus. Sequential desktop sessions must not keep
the previous compositor's routing/display environment. Concurrent graphical
logins cannot have independent routing on that shared bus; leave them untouched.
"""
import logging
import os
import subprocess
import time
from gi.repository import Gio, GLib


def exclusive_graphical_login():
    """Ask logind about this process, not a caller-supplied session identifier."""
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)

        def call(path, interface, method, signature, values):
            result = bus.call_sync('org.freedesktop.login1', path, interface, method,
                GLib.Variant(signature, values) if signature else None,
                None, Gio.DBusCallFlags.NONE, 1500, None)
            if result.get_size() > 131072:
                raise ValueError('Oversized login service reply')
            return result.unpack()[0]

        manager = '/org/freedesktop/login1'
        current = call(manager, 'org.freedesktop.login1.Manager',
                       'GetSessionByPID', '(u)', (os.getpid(),))
        sessions = call(manager, 'org.freedesktop.login1.Manager', 'ListSessions', None, ())
        if len(sessions) > 128:
            return False
        own_login = False
        deadline = time.monotonic() + 3
        for _ident, uid, _user, _seat, path in sessions:
            if time.monotonic() > deadline:
                return False
            if uid != os.getuid():
                continue
            values = call(path, 'org.freedesktop.DBus.Properties', 'GetAll',
                          '(s)', ('org.freedesktop.login1.Session',))
            graphical = values.get('Type') in ('wayland', 'x11')
            if path == current:
                own_login = graphical
            elif graphical and values.get('State') != 'closing':
                return False
        return own_login
    except (GLib.Error, ValueError):
        logging.warning('Cannot establish exclusive graphical login; shared services kept intact')
        return False


class PortalSession:
    def __init__(self):
        self.owned = False

    @staticmethod
    def target(action, unit='graphical-session.target'):
        subprocess.run(['systemctl', '--user', action, unit],
                       check=True, timeout=8)

    def start(self):
        if not exclusive_graphical_login():
            logging.warning('Shared graphical login: portal routing may belong to another desktop')
            return
        # PartOf=graphical-session.target is the established portal lifecycle.
        # Stop stale providers even if a former native preview omitted the target.
        self.target('stop')
        # Even a failed start can have queued graphical-service jobs. Own the
        # cleanup as soon as the old exclusive target has been stopped.
        self.owned = True
        # The passive graphical target refuses manual start; our session target
        # pulls it in through the documented BindsTo dependency instead.
        self.target('start', 'saffroncore-native-session.target')

    def close(self):
        if self.owned and exclusive_graphical_login():
            try:
                self.target('stop')
            except (subprocess.SubprocessError, OSError):
                logging.exception('Could not finish native graphical-service shutdown')
        self.owned = False
