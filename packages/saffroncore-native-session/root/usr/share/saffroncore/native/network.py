"""On-demand Ethernet state and explicit actions using NetworkManager.

No settings/secret writes, subprocesses, polling or authorization overrides.
GPL-3.0-or-later, SaffronCore Project 2026.
"""
import gi
gi.require_version('NM', '1.0')
from gi.repository import Gio, GLib, GObject, NM

MAX_DEVICES = 32
MAX_PROFILES = 32


def text(value, limit=160):
    return ''.join(c if c.isprintable() else ' ' for c in (value or '')[:limit])


def ip_details(config):
    if config is None:
        return {'addresses': [], 'gateway': '', 'dns': []}
    return {'addresses': [text(f'{a.get_address()}/{a.get_prefix()}') for a in config.get_addresses()[:8]],
            'gateway': text(config.get_gateway()),
            'dns': [text(address) for address in config.get_nameservers()[:8]]}


class Network:
    def __init__(self, changed):
        self.changed = changed
        self.closed = False
        self.client = None
        self.cancel = Gio.Cancellable()
        self.handlers = []
        self.watched = {}
        self.timer = 0
        self.operation = None
        self.error = ''
        self.loading = True
        self.devices = []
        self.limited = False
        self.ready_timer = GLib.timeout_add_seconds(10, self._init_timeout)
        NM.Client.new_async(self.cancel, self._ready)

    def _init_timeout(self):
        self.ready_timer = 0
        self.loading = False
        self.cancel.cancel()
        self.error = 'Network information took too long to load. Try Refresh.'
        self.changed()
        return False

    def _ready(self, _source, result):
        try:
            client = NM.Client.new_finish(result)
        except GLib.Error:
            if not self.closed:
                self.loading = False
                self.error = 'Network information is unavailable. Try Refresh.'
                self.changed()
            return
        finally:
            if self.ready_timer:
                GLib.source_remove(self.ready_timer)
                self.ready_timer = 0
        if self.closed:
            return
        self.client = client
        self.loading = False
        for signal in ('notify::nm-running', 'device-added', 'device-removed',
                       'connection-added', 'connection-removed', 'notify::active-connections'):
            self.handlers.append((client, client.connect(signal, self._schedule)))
        self._refresh()

    @property
    def available(self):
        return bool(self.client and self.client.get_nm_running())

    def _schedule(self, *_):
        if not self.closed and not self.timer:
            self.timer = GLib.timeout_add(80, self._refresh)

    def _refresh(self):
        self.timer = 0
        if self.closed:
            return False
        devices = [d for d in self.client.get_devices() if d.get_device_type() == NM.DeviceType.ETHERNET] if self.available else []
        self.limited = len(devices) > MAX_DEVICES
        observed = set()
        rows = []
        for device in devices[:MAX_DEVICES]:
            observed.add(device)
            state = device.get_state()
            active = device.get_active_connection()
            profiles = [c for c in device.get_available_connections() if c.get_connection_type() == '802-3-ethernet']
            self.limited |= len(profiles) > MAX_PROFILES
            # Listen to bounded objects already cached by libnm. No D-Bus fetch
            # per signal and no timer once pending changes have been rendered.
            for config in (device.get_ip4_config(), device.get_ip6_config()):
                if config:
                    observed.add(config)
            items = []
            for profile in profiles[:MAX_PROFILES]:
                observed.add(profile)
                items.append({'path': profile.get_path(), 'uuid': profile.get_uuid(),
                              'name': text(profile.get_id()),
                              'requires_auth': profile.get_setting_802_1x() is not None})
            connected = state == NM.DeviceState.ACTIVATED
            status = ('Connected' if connected else 'Connecting…' if NM.DeviceState.PREPARE <= state <= NM.DeviceState.SECONDARIES
                      else 'Disconnecting…' if state == NM.DeviceState.DEACTIVATING
                      else 'Not managed by NetworkManager' if state == NM.DeviceState.UNMANAGED
                      else 'Cable unplugged' if not device.get_carrier()
                      else 'Connection failed' if state == NM.DeviceState.FAILED else 'Not connected')
            rows.append({'path': NM.Object.get_path(device), 'name': text(device.get_iface()), 'state': int(state),
                         'status': status, 'connected': connected, 'carrier': device.get_carrier(),
                         'managed': device.get_managed(), 'active': active.get_uuid() if active else '',
                         'active_name': text(active.get_id()) if active else '', 'profiles': items,
                         'mac': text(device.get_hw_address()), 'speed': device.get_speed(),
                         'ipv4': ip_details(device.get_ip4_config()), 'ipv6': ip_details(device.get_ip6_config())})
        for obj in list(self.watched):
            if obj not in observed:
                GObject.signal_handler_disconnect(obj, self.watched.pop(obj))
        for obj in observed:
            if obj not in self.watched:
                self.watched[obj] = obj.connect('changed' if isinstance(obj, NM.RemoteConnection) else 'notify', self._schedule)
        self.devices = rows
        if self.operation:
            op = self.operation
            row = next((r for r in rows if r['path'] == op['device']), None)
            if not self.available or row is None:
                self._finish_operation('The network service or adapter became unavailable. Check its current status before retrying.')
            elif op['accepted']:
                if op['kind'] == 'disconnect' and row['state'] in (NM.DeviceState.DISCONNECTED, NM.DeviceState.UNAVAILABLE):
                    self._finish_operation()
                elif op['kind'] == 'connect':
                    if row['connected'] and row['active'] == op['uuid']:
                        self._finish_operation()
                    elif row['state'] == NM.DeviceState.FAILED:
                        self._finish_operation('The connection failed. Check the cable and saved connection settings.')
        self.changed()
        return False

    def _find_device(self, path):
        if self.closed or not self.available or self.operation:
            return None
        devices = [d for d in self.client.get_devices() if d.get_device_type() == NM.DeviceType.ETHERNET]
        return next((d for d in devices[:MAX_DEVICES] if NM.Object.get_path(d) == path and d.get_managed()), None)

    def _begin(self, kind, device, uuid=''):
        self.error = ''
        op = {'kind': kind, 'device': NM.Object.get_path(device), 'uuid': uuid, 'accepted': False,
              'cancel': Gio.Cancellable(), 'timer': 0}
        self.operation = op
        def timeout():
            op['timer'] = 0
            if self.operation is op:
                self._finish_operation('The request timed out. NetworkManager may still finish; check the current connection status.')
                self._schedule()
            return False
        op['timer'] = GLib.timeout_add_seconds(45, timeout)
        self.changed()
        return op

    def _finish_operation(self, error=''):
        op, self.operation = self.operation, None
        if op:
            if op['timer']:
                GLib.source_remove(op['timer'])
            op['cancel'].cancel()
        self.error = error

    def connect(self, device_path, profile_path):
        device = self._find_device(device_path)
        if not device or not device.get_carrier() or device.get_active_connection():
            return False
        profiles = [p for p in device.get_available_connections() if p.get_connection_type() == '802-3-ethernet']
        profile = next((p for p in profiles[:MAX_PROFILES] if p.get_path() == profile_path
                        and p.get_setting_802_1x() is None), None)
        if not profile:
            return False
        op = self._begin('connect', device, profile.get_uuid())
        def done(client, result):
            try:
                client.activate_connection_finish(result)
            except GLib.Error:
                if self.operation is op:
                    self._finish_operation('Could not connect. Check the saved settings and your permission to control networking.')
            else:
                if self.operation is op:
                    op['accepted'] = True
            self._schedule()
        self.client.activate_connection_async(profile, device, None, op['cancel'], done)
        return True

    def disconnect(self, device_path, expected_uuid):
        device = self._find_device(device_path)
        active = device.get_active_connection() if device else None
        # A confirmation must never disconnect a different connection that
        # replaced the one the user was shown.
        if not active or active.get_uuid() != expected_uuid:
            return False
        op = self._begin('disconnect', device)
        def done(source, result):
            try:
                source.disconnect_finish(result)
            except GLib.Error:
                if self.operation is op:
                    self._finish_operation('Could not disconnect. Check your permission to control networking.')
            else:
                if self.operation is op:
                    op['accepted'] = True
            self._schedule()
        device.disconnect_async(op['cancel'], done)
        return True

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.cancel.cancel()
        self._finish_operation()
        for name in ('timer', 'ready_timer'):
            timer = getattr(self, name)
            if timer:
                GLib.source_remove(timer)
                setattr(self, name, 0)
        for obj, ident in self.handlers:
            GObject.signal_handler_disconnect(obj, ident)
        self.handlers.clear()
        for obj, ident in self.watched.items():
            GObject.signal_handler_disconnect(obj, ident)
        self.watched.clear()
        self.client = None
