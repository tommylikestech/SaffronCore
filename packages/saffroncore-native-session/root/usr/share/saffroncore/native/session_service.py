"""Observe a required user service without another daemon or idle polling.

The session target owns activation and shutdown. Loss of a required service
retains the prototype supervisor's existing session-failure behavior.
GPL-3.0-or-later, SaffronCore Project 2026.
"""
import logging
from gi.repository import Gio, GLib


class SessionService:
    def __init__(self, name, failed):
        self.name = name
        self.failed = failed
        self.closed = False
        self.subscription = self.owner_watch = 0
        self.manager_subscribed = False
        self.manager_owner = ''
        self.recovery_timer = 0
        # systemd subscriptions belong to a D-Bus connection. A private one
        # prevents cleanup from unsubscribing another component in this process.
        self.bus = Gio.DBusConnection.new_for_address_sync(
            Gio.dbus_address_get_for_bus_sync(Gio.BusType.SESSION, None),
            Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,
            None, None)
        self.bus.set_exit_on_close(False)
        try:
            owner = self.call('/org/freedesktop/DBus', 'org.freedesktop.DBus',
                'GetNameOwner', '(s)', ('org.freedesktop.systemd1',), destination='org.freedesktop.DBus')
            self.attach_manager(owner)
            self.owner_watch = Gio.bus_watch_name_on_connection(self.bus,
                'org.freedesktop.systemd1', Gio.BusNameWatcherFlags.NONE,
                self.manager_appeared, self.manager_vanished)
        except Exception:
            self.close()
            raise

    def call(self, path, interface, method, signature, values, *, destination='org.freedesktop.systemd1'):
        reply = self.bus.call_sync(destination, path, interface, method,
            GLib.Variant(signature, values) if signature else None, None, Gio.DBusCallFlags.NONE, 1500, None)
        if reply.get_size() > 65536:
            raise RuntimeError('Oversized service-manager reply')
        values = reply.unpack()
        return values[0] if values else None

    def attach_manager(self, owner):
        self.manager_owner = owner
        self.path = self.call('/org/freedesktop/systemd1', 'org.freedesktop.systemd1.Manager',
                              'GetUnit', '(s)', (self.name,))
        try:
            self.call('/org/freedesktop/systemd1', 'org.freedesktop.systemd1.Manager',
                      'Subscribe', None, ())
        except GLib.Error as error:
            # Reexecution preserves the private connection's subscription.
            # Accept only that precise result; other errors remain failures.
            if Gio.DBusError.get_remote_error(error) != 'org.freedesktop.systemd1.AlreadySubscribed':
                raise
        self.manager_subscribed = True
        if self.subscription:
            self.bus.signal_unsubscribe(self.subscription)
        # Observe before reading so a transition during startup is not missed.
        self.subscription = self.bus.signal_subscribe('org.freedesktop.systemd1',
            'org.freedesktop.DBus.Properties', 'PropertiesChanged', self.path,
            'org.freedesktop.systemd1.Unit', Gio.DBusSignalFlags.NONE, self.changed)
        state = self.call(self.path, 'org.freedesktop.DBus.Properties', 'Get',
            '(ss)', ('org.freedesktop.systemd1.Unit', 'ActiveState'))
        if state not in ('active', 'reloading'):
            raise RuntimeError(f'Required session service is not ready: {self.name}')

    def manager_appeared(self, _bus, _name, owner):
        if self.closed or (owner == self.manager_owner and self.manager_subscribed):
            return
        try:
            self.attach_manager(owner)
        except (GLib.Error, RuntimeError) as error:
            self.failure(f'Could not re-establish required service state: {error}')
            return
        if self.recovery_timer:
            GLib.source_remove(self.recovery_timer)
            self.recovery_timer = 0

    def manager_vanished(self, *_):
        if self.closed:
            return
        self.manager_owner = ''
        self.manager_subscribed = False
        if self.subscription:
            self.bus.signal_unsubscribe(self.subscription)
            self.subscription = 0
        # Normal system maintenance can reexecute the user manager while its
        # services continue running. This is a bounded recovery window, not an
        # idle poll or a reason to immediately discard the user's desktop.
        if not self.recovery_timer:
            self.recovery_timer = GLib.timeout_add_seconds(8, self.manager_timeout)

    def manager_timeout(self):
        self.recovery_timer = 0
        self.failure('User service manager did not return')
        return False

    def changed(self, _bus, _sender, _path, _interface, _signal, parameters):
        if self.closed or _sender != self.manager_owner:
            return
        if parameters.get_size() > 65536:
            self.failure('Oversized service-manager signal')
            return
        _unit_interface, values, invalidated = parameters.unpack()
        if 'ActiveState' in invalidated:
            self.failure('Required service state became unavailable')
        elif 'ActiveState' in values and values['ActiveState'] not in ('active', 'reloading'):
            self.failure('Required service stopped')

    def failure(self, reason):
        if not self.closed:
            logging.error('%s: %s', self.name, reason)
            self.close()
            self.failed()

    def close(self):
        if self.closed:
            return
        self.closed = True
        if self.recovery_timer:
            GLib.source_remove(self.recovery_timer)
            self.recovery_timer = 0
        if self.subscription:
            self.bus.signal_unsubscribe(self.subscription)
            self.subscription = 0
        if self.owner_watch:
            Gio.bus_unwatch_name(self.owner_watch)
            self.owner_watch = 0
        if self.manager_subscribed and not self.bus.is_closed():
            try:
                self.call('/org/freedesktop/systemd1', 'org.freedesktop.systemd1.Manager',
                          'Unsubscribe', None, ())
            except (GLib.Error, RuntimeError):
                pass
        self.manager_subscribed = False
        if not self.bus.is_closed():
            self.bus.close(None, None, None)
