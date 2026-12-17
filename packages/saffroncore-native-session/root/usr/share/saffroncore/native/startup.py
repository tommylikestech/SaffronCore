#!/usr/bin/python3
"""Session-scoped agents; no global autostart or system configuration mutation."""
import os
import logging
from pathlib import Path
import subprocess
import signal
from gi.repository import Gio, GLib
from portal_session import PortalSession, exclusive_graphical_login
from session_service import SessionService

BASE = Path(__file__).resolve().parent

def main():
    children = []
    loop = GLib.MainLoop()
    stopping = False
    idle_process = None
    portals = PortalSession()
    notifications = None
    def stop():
        loop.quit()
        return GLib.SOURCE_REMOVE
    for signum in (signal.SIGTERM, signal.SIGINT):
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signum, stop)
    def start(argv, critical=True):
        process = subprocess.Popen(argv)
        children.append(process)
        def exited(_pid, status):
            process.returncode = os.waitstatus_to_exitcode(status)
            children.remove(process)
            if (critical or process is idle_process) and not stopping:
                loop.quit()
        GLib.child_watch_add(GLib.PRIORITY_DEFAULT, process.pid, exited)
        return process
    try:
        protocols = subprocess.run(['wayland-info'],check=True,capture_output=True,
                                   text=True,timeout=5).stdout
        if not exclusive_graphical_login():
            raise RuntimeError('Native desktop needs an exclusive graphical login; sign out of the other desktop first')
        # GDM must know the authenticated compositor has taken over before a
        # later service failure ends it. Registering only from the final shell
        # left the old greeter unable to accept another login on early failure.
        # This announces compositor startup, not full desktop readiness.
        if os.environ.get('GDMSESSION'):
            bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            bus.call_sync('org.gnome.DisplayManager', '/org/gnome/DisplayManager/Manager',
                'org.gnome.DisplayManager.Manager', 'RegisterSession',
                GLib.Variant('(a{sv})', ({},)), None, Gio.DBusCallFlags.NONE, 3000, None)
            logging.info('Native compositor registered with GDM; starting required desktop services')
        if 'ext_session_lock_manager_v1' not in protocols:
            raise RuntimeError('Native session refused: compositor lock protocol unavailable')
        subprocess.run(['dbus-update-activation-environment', '--systemd',
                        'WAYLAND_DISPLAY', 'DISPLAY', 'XDG_CURRENT_DESKTOP',
                        'XCURSOR_THEME', 'XCURSOR_SIZE',
                        'XDG_SESSION_TYPE', 'XDG_SESSION_DESKTOP'], check=True, timeout=10)
        portals.start()
        if not portals.owned:
            raise RuntimeError('Native desktop needs an exclusive graphical login; sign out of the other desktop first')
        notifications = SessionService('saffroncore-native-notifications.service', stop)
        start(['/usr/libexec/polkit-mate-authentication-agent-1'])
        # The native target owns Debian's NetworkManager secret agent and its
        # bounded crash restart. It is wanted, not required: a network-agent
        # failure does not terminate the user's desktop. Home owns selection;
        # the established agent/keyring owns credentials.
        screen = Gio.Settings.new('org.gnome.desktop.screensaver')
        session = Gio.Settings.new('org.gnome.desktop.session')
        def configure_idle(*_):
            nonlocal idle_process
            if idle_process and idle_process.poll() is None:
                idle_process.terminate()
            idle = ['swayidle', '-w', 'lock', 'saffroncore-native-lock',
                    'before-sleep', 'saffroncore-native-lock']
            if screen.get_boolean('lock-enabled') and session.get_uint('idle-delay'):
                delay = session.get_uint('idle-delay') + screen.get_uint('lock-delay')
                idle += ['timeout', str(delay), 'saffroncore-native-lock']
            # An intentional replacement is not a fatal agent exit.
            process = start(idle, critical=False)
            idle_process = process
        screen.connect('changed', configure_idle)
        session.connect('changed::idle-delay', configure_idle)
        configure_idle()
        if not os.environ.get('SAFFRONCORE_SKIP_DISPLAY_SETTINGS'):
            try:
                from displays import restore_saved
                restore_saved()
            except Exception as error:
                logging.warning('Saved native display settings were not restored: %s', error)
        # Real existing application, not a parallel settings implementation.
        start(['/usr/bin/saffroncore-native-shell'])
        loop.run()
    finally:
        stopping = True
        if notifications:
            notifications.close()
        portals.close()
        for child in reversed(children):
            if child.poll() is None:
                child.terminate()
        for child in children:
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
        # Never leave a compositor with missing desktop/security agents.
        owner = os.environ.get('SAFFRONCORE_SESSION_PID', '')
        if owner.isdecimal():
            try:
                os.kill(int(owner), signal.SIGTERM)
            except ProcessLookupError:
                pass

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    main()
