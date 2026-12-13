"""Bounded, event-driven Wi-Fi controls; NetworkManager owns authorization/secrets.

GPL-3.0-or-later, SaffronCore Project 2026.
"""
import getpass
import uuid
import gi
gi.require_version('NM', '1.0')
from gi.repository import Gio, GLib, GObject, NM
from network import text, ip_details

MAX_DEVICES, MAX_APS, MAX_PROFILES = 16, 128, 128
SEC = getattr(NM, '80211ApSecurityFlags')
FLAGS = getattr(NM, '80211ApFlags')


def security(ap):
    flags = ap.get_rsn_flags() | ap.get_wpa_flags()
    if flags & (SEC.KEY_MGMT_802_1X | SEC.KEY_MGMT_EAP_SUITE_B_192):
        return 'enterprise', 'Enterprise'
    if flags & SEC.KEY_MGMT_SAE:
        return 'sae', 'WPA3 Personal'
    if flags & SEC.KEY_MGMT_PSK:
        return 'wpa-psk', 'WPA2 Personal' if ap.get_rsn_flags() else 'WPA Personal'
    if flags & SEC.KEY_MGMT_OWE:
        return 'owe', 'Enhanced Open'
    if ap.get_flags() & FLAGS.PRIVACY or flags:
        return 'unsupported', 'Advanced security'
    return 'open', 'Open network'


class Wifi:
    def __init__(self, changed):
        self.changed = changed
        self.closed = False
        self.client = None
        self.cancel = Gio.Cancellable()
        self.handlers, self.watched = [], {}
        self.timer = 0
        self.operation = None
        self.error = ''
        self.loading = True
        self.limited = False
        self.devices = []
        self.agent = False
        self.agent_watch = Gio.bus_watch_name(Gio.BusType.SESSION,
            'org.freedesktop.network-manager-applet', Gio.BusNameWatcherFlags.NONE,
            lambda *_: self._agent(True), lambda *_: self._agent(False))
        self.ready_timer = GLib.timeout_add_seconds(10, self._init_timeout)
        NM.Client.new_async(self.cancel, self._ready)

    def _agent(self, available):
        self.agent = available
        self._schedule()

    @property
    def available(self):
        return bool(self.client and self.client.get_nm_running())

    @property
    def enabled(self):
        return bool(self.available and self.client.wireless_get_enabled())

    @property
    def hardware_enabled(self):
        return bool(self.available and self.client.wireless_hardware_get_enabled())

    def _init_timeout(self):
        self.ready_timer = 0
        self.loading = False
        self.cancel.cancel()
        self.error = 'Wi-Fi information took too long to load. Close and reopen this panel to retry.'
        self.changed()
        return False

    def _ready(self, _source, result):
        try:
            client = NM.Client.new_finish(result)
        except GLib.Error:
            if not self.closed:
                self.loading = False
                self.error = 'Wi-Fi information is unavailable. Close and reopen this panel to retry.'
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
        for signal in ('notify::nm-running', 'notify::wireless-enabled', 'notify::wireless-hardware-enabled',
                       'device-added', 'device-removed', 'connection-added', 'connection-removed',
                       'notify::active-connections'):
            self.handlers.append((client, client.connect(signal, self._schedule)))
        self._refresh()

    def _schedule(self, *_):
        if not self.closed and not self.timer:
            self.timer = GLib.timeout_add(80, self._refresh)

    def _refresh(self):
        self.timer = 0
        if self.closed:
            return False
        devices = [d for d in self.client.get_devices() if isinstance(d, NM.DeviceWifi)] if self.available else []
        self.limited = len(devices) > MAX_DEVICES
        observed, rows = set(), []
        if self.operation and self.operation.get('active'):
            observed.add(self.operation['active'])
        for device in devices[:MAX_DEVICES]:
            observed.add(device)
            active = device.get_active_connection()
            current = device.get_active_access_point()
            profiles = device.get_available_connections()
            aps = device.get_access_points()
            self.limited |= len(profiles) > MAX_PROFILES or len(aps) > MAX_APS
            profiles = profiles[:MAX_PROFILES]
            observed.update(profiles)
            # Always include the currently used AP, even in a very busy scan.
            aps = ([current] if current else []) + [a for a in aps if a != current][:MAX_APS-1]
            groups = {}
            for ap in aps:
                observed.add(ap)
                ssid = ap.get_ssid()
                if ssid is None or not 0 < ssid.get_size() <= 32:
                    continue
                raw = bytes(ssid.get_data())
                kind, label = security(ap)
                key = raw.hex()+':'+kind
                compatible = [p for p in profiles if ap.connection_valid(p)]
                compatible.sort(key=lambda p: (not (active and p.get_uuid() == active.get_uuid()), p.get_id(), p.get_uuid()))
                used = ap == current and active is not None
                item = {'key':key, 'path':NM.Object.get_path(ap), 'name':text(NM.utils_ssid_to_utf8(raw)),
                        'kind':kind, 'security':label, 'strength':int(ap.get_strength()),
                        'active':used, 'profiles':[{'path':p.get_path(), 'uuid':p.get_uuid(), 'name':text(p.get_id())} for p in compatible],
                        'profile':compatible[0].get_path() if compatible else '',
                        'frequency':int(ap.get_frequency())}
                previous = groups.get(key)
                if previous is None or (used, item['strength']) > (previous['active'], previous['strength']):
                    groups[key] = item
            for config in (device.get_ip4_config(), device.get_ip6_config()):
                if config:
                    observed.add(config)
            state = device.get_state()
            reason = device.get_state_reason()
            rows.append({'path':NM.Object.get_path(device), 'name':text(device.get_iface()),
                         'managed':device.get_managed(), 'state':int(state), 'reason':int(reason),
                         'connected':state == NM.DeviceState.ACTIVATED,
                         'active':active.get_uuid() if active else '',
                         'active_name':text(active.get_id()) if active else '',
                         'networks':sorted(groups.values(), key=lambda a: (not a['active'], a['name'].casefold(), a['key'])),
                         'ipv4':ip_details(device.get_ip4_config()), 'ipv6':ip_details(device.get_ip6_config()),
                         'last_scan':device.get_last_scan()})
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
            if not self.available or (op['device'] and row is None):
                self._finish('The Wi-Fi service or adapter became unavailable. Check its current status before retrying.')
            elif op['accepted'] and row:
                if op['kind'] == 'connect':
                    if row['connected'] and row['active'] == op['uuid']:
                        self._finish()
                    elif op.get('active') and op['active'].get_state() == NM.ActiveConnectionState.DEACTIVATED:
                        self._finish('The connection did not complete. Check the password, signal and network settings, then try again.')
                elif op['kind'] == 'disconnect' and row['state'] in (NM.DeviceState.DISCONNECTED, NM.DeviceState.UNAVAILABLE):
                    self._finish()
        self.changed()
        return False

    def _device(self, path):
        if self.closed or not self.available:
            return None
        devices = [d for d in self.client.get_devices() if isinstance(d, NM.DeviceWifi)]
        return next((d for d in devices[:MAX_DEVICES] if NM.Object.get_path(d) == path and d.get_managed()), None)

    def _target(self, path, key):
        row = next((r for r in self.devices if r['path'] == path), None)
        item = next((a for a in row['networks'] if a['key'] == key), None) if row else None
        device = self._device(path)
        ap = next((a for a in device.get_access_points() if NM.Object.get_path(a) == item['path']), None) if device and item else None
        return device, ap, item

    def _begin(self, kind, path='', connection_uuid=''):
        self.error = ''
        op = {'kind':kind, 'device':path, 'uuid':connection_uuid, 'accepted':False, 'active':None,
              'cancel':Gio.Cancellable(), 'timer':0}
        self.operation = op
        def timeout():
            op['timer'] = 0
            if self.operation is op:
                self._finish('The request took too long. NetworkManager may still finish; check the current status before retrying.')
                self._schedule()
            return False
        op['timer'] = GLib.timeout_add_seconds(90 if kind == 'connect' else 30, timeout)
        self.changed()
        return op

    def _finish(self, error=''):
        op, self.operation = self.operation, None
        if op:
            if op['timer']:
                GLib.source_remove(op['timer'])
            op['cancel'].cancel()
        self.error = error

    def scan(self, path):
        device = self._device(path)
        if not device or self.operation or not self.enabled or not self.hardware_enabled:
            return False
        op = self._begin('scan', path)
        def done(source, result):
            error = ''
            try:
                source.request_scan_finish(result)
            except GLib.Error:
                error = 'A new scan is not available yet. Wait a moment and try again.'
            if self.operation is op:
                self._finish(error)
            self._schedule()
        device.request_scan_async(op['cancel'], done)
        return True

    def set_enabled(self, enabled):
        if self.closed or not self.available or self.operation or not self.hardware_enabled:
            return False
        op = self._begin('radio')
        def done(bus, result):
            error = ''
            try:
                bus.call_finish(result)
            except GLib.Error:
                error = 'Could not change Wi-Fi. Check the hardware switch and your permission to control networking.'
            if self.operation is op:
                self._finish(error)
            self._schedule()
        self.client.get_dbus_connection().call('org.freedesktop.NetworkManager', '/org/freedesktop/NetworkManager',
            'org.freedesktop.DBus.Properties', 'Set', GLib.Variant('(ssv)',
            ('org.freedesktop.NetworkManager', 'WirelessEnabled', GLib.Variant('b', bool(enabled)))),
            None, Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION, 25000, op['cancel'], done)
        return True

    def connect(self, path, key, expected_profile):
        device, ap, item = self._target(path, key)
        if self.operation or not device or not ap or not self.enabled or not self.hardware_enabled:
            return False
        # Revalidate the exact saved profile selected before any confirmation.
        profiles = device.get_available_connections()[:MAX_PROFILES]
        profile = next((p for p in profiles if p.get_path() == expected_profile and ap.connection_valid(p)), None)
        if expected_profile and profile is None:
            return False
        if not expected_profile and item['profile']:
            return False
        if not profile and (item['kind'] in ('enterprise', 'unsupported') or
                            (item['kind'] in ('sae', 'wpa-psk') and not self.agent)):
            return False
        if profile:
            connection_uuid = profile.get_uuid()
        else:
            profile = NM.SimpleConnection.new()
            connection_uuid = str(uuid.uuid4())
            setting = NM.SettingConnection.new()
            setting.set_property('id', item['name'])
            setting.set_property('uuid', connection_uuid)
            setting.set_property('type', '802-11-wireless')
            setting.add_permission('user', getpass.getuser(), None)
            profile.add_setting(setting)
            wireless = NM.SettingWireless.new()
            wireless.set_property('ssid', ap.get_ssid())
            wireless.set_property('mode', 'infrastructure')
            profile.add_setting(wireless)
            if item['kind'] != 'open':
                credentials = NM.SettingWirelessSecurity.new()
                credentials.set_property('key-mgmt', item['kind'])
                if item['kind'] in ('sae', 'wpa-psk'):
                    # The established secret agent/keyring owns this secret.
                    # Home never reads, logs or writes a wireless password.
                    credentials.set_property('psk-flags', NM.SettingSecretFlags.AGENT_OWNED)
                profile.add_setting(credentials)
        op = self._begin('connect', path, connection_uuid)
        def done(client, result):
            try:
                if expected_profile:
                    active = client.activate_connection_finish(result)
                else:
                    active, _ = client.add_and_activate_connection2_finish(result)
            except GLib.Error:
                if self.operation is op:
                    self._finish('Could not start the connection. Check your network settings and permission to connect.')
            else:
                if self.operation is op:
                    op['accepted'] = True
                    # Observe this activation, not the old connection's final
                    # device events while switching between wireless networks.
                    op['active'] = active
            self._schedule()
        if expected_profile:
            self.client.activate_connection_async(profile, device, NM.Object.get_path(ap), op['cancel'], done)
        else:
            self.client.add_and_activate_connection2(profile, device, NM.Object.get_path(ap),
                GLib.Variant('a{sv}', {'persist':GLib.Variant('s', 'disk')}), op['cancel'], done)
        return True

    def disconnect(self, path, expected_uuid):
        device = self._device(path)
        active = device.get_active_connection() if device else None
        if not active or active.get_uuid() != expected_uuid:
            return False
        # Explicitly cancelling the user's current connection is different from
        # merely closing Home, which leaves NetworkManager's request running.
        self._finish()
        op = self._begin('disconnect', path)
        def done(source, result):
            try:
                source.disconnect_finish(result)
            except GLib.Error:
                if self.operation is op:
                    self._finish('Could not disconnect. Check your permission to control networking.')
            else:
                if self.operation is op:
                    op['accepted'] = True
            self._schedule()
        device.disconnect_async(op['cancel'], done)
        return True

    def forget(self, path, key, profile_path, expected_uuid):
        device, ap, item = self._target(path, key)
        if self.operation or not device or not ap:
            return False
        active = device.get_active_connection()
        profile = next((p for p in device.get_available_connections()[:MAX_PROFILES]
                        if p.get_path() == profile_path and p.get_uuid() == expected_uuid and ap.connection_valid(p)), None)
        if not profile or (active and active.get_uuid() == expected_uuid):
            return False
        op = self._begin('forget', path)
        def done(source, result):
            error = ''
            try:
                source.delete_finish(result)
            except GLib.Error:
                error = 'Could not forget the saved connection. Check your permission to change it.'
            if self.operation is op:
                self._finish(error)
            self._schedule()
        profile.delete_async(op['cancel'], done)
        return True

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.cancel.cancel()
        self._finish()
        for name in ('timer', 'ready_timer'):
            ident = getattr(self, name)
            if ident:
                GLib.source_remove(ident)
                setattr(self, name, 0)
        for obj, ident in self.handlers:
            GObject.signal_handler_disconnect(obj, ident)
        self.handlers.clear()
        for obj, ident in self.watched.items():
            GObject.signal_handler_disconnect(obj, ident)
        self.watched.clear()
        Gio.bus_unwatch_name(self.agent_watch)
        self.agent_watch = 0
        self.client = None
