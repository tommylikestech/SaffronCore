"""Existing Focus preferences, with the native notification service adapter."""
import math
import logging
from gi.repository import Gio, GLib

class Focus:
    def __init__(self, settings, changed, bus):
        self.settings, self.changed = settings, changed
        self.notifications = Gio.Settings.new('org.gnome.desktop.notifications')
        self.updating = self.closed = False
        self.timer = 0
        self.process = None
        self.applied = None
        self.interacting = False
        self.bus = bus
        self.subscription = bus.signal_subscribe('org.freedesktop.DBus','org.freedesktop.DBus',
            'NameOwnerChanged','/org/freedesktop/DBus','org.freedesktop.Notifications',
            Gio.DBusSignalFlags.NONE,self.service_changed)
        self.connections = [(settings, settings.connect('changed::focus-until', self.sync)),
            (self.notifications, self.notifications.connect('changed::show-banners', self.banners_changed))]
        self.sync()

    def service_changed(self,_bus,_sender,_path,_interface,_signal,parameters):
        if parameters.unpack()[2]:
            self.applied = None
            self.apply_quiet()

    @property
    def remaining(self):
        return max(0, self.settings.get_int64('focus-until')-int(GLib.get_real_time()/1000000))

    @property
    def text(self):
        return f'Focus · {math.ceil(self.remaining/60)} min' if self.remaining else 'Focus'

    def toggle(self):
        self.settings.set_int64('focus-until', 0 if self.remaining else
            int(GLib.get_real_time()/1000000)+self.settings.get_int('focus-duration')*60)

    def banners_changed(self, *_):
        if not self.updating and self.remaining and self.notifications.get_boolean('show-banners'):
            self.settings.set_int64('focus-until', 0)
        self.sync()

    def sync(self, *_):
        if self.updating or self.closed:
            return False
        self.updating = True
        if self.remaining:
            if not self.settings.get_boolean('focus-owns-banners'):
                self.settings.set_boolean('focus-previous-banners',self.notifications.get_boolean('show-banners'))
                self.settings.set_boolean('focus-owns-banners',True)
                self.notifications.set_boolean('show-banners',False)
        elif self.settings.get_boolean('focus-owns-banners'):
            if not self.notifications.get_boolean('show-banners'):
                self.notifications.set_boolean('show-banners',self.settings.get_boolean('focus-previous-banners'))
            self.settings.set_boolean('focus-owns-banners',False)
            self.settings.set_int64('focus-until',0)
        self.updating = False
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
        if self.remaining:
            def expired():
                self.timer = 0
                return self.sync()
            self.timer = GLib.timeout_add_seconds(min(60,self.remaining), expired)
        self.apply_quiet()
        self.changed()
        return False

    def apply_quiet(self):
        wanted = self.interacting or not self.notifications.get_boolean('show-banners')
        if self.closed or self.process or self.applied == wanted:
            return
        try:
            self.process = Gio.Subprocess.new(['makoctl','mode','-a' if wanted else '-r','saffroncore-quiet'],
                Gio.SubprocessFlags.STDOUT_SILENCE | Gio.SubprocessFlags.STDERR_SILENCE)
        except GLib.Error:
            logging.warning('Could not update native notification mode')
            return
        def done(child,result):
            self.process = None
            try:
                if child.wait_check_finish(result):
                    self.applied = wanted
            except GLib.Error:
                logging.warning('Native notification mode was not applied')
                return
            self.apply_quiet()
        self.process.wait_check_async(None,done)

    def set_interacting(self, value):
        # Suppress overlapping banners while the bar is expanded. This does not
        # change Focus, the user's banner preference or the notification store.
        if self.interacting != value:
            self.interacting = value
            self.apply_quiet()

    def close(self):
        self.closed = True
        if self.timer:
            GLib.source_remove(self.timer)
        for obj, connection in self.connections:
            obj.disconnect(connection)
        self.bus.signal_unsubscribe(self.subscription)
        if self.process:
            self.process.force_exit()
        # Preserve the user's deadline across logout/session changes; the next
        # adapter restores the previous banner setting on expiry.
