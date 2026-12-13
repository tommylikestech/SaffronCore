"""Event-driven hardware state and explicit user actions for native surfaces.

NetworkManager, UPower, PipeWire's PulseAudio compatibility service and power
profiles retain ownership of hardware and authorization. No privileged helper.
SaffronCore Project 2026, GPL-3.0-or-later.
"""
import gi
gi.require_version('NM', '1.0')
from gi.repository import Gio, GLib, NM
import re
import math
from commands import Commands

def value(proxy, name, fallback=None):
    item = proxy.get_cached_property(name) if proxy else None
    return item.unpack() if item is not None else fallback

def battery_state(present, percentage, state, seconds, *, available=True):
    """Pure formatting also used by QA without inventing hardware values."""
    if (not available or not isinstance(present, bool) or
            (present and (not isinstance(percentage, (int, float)) or not math.isfinite(percentage)))):
        return {'available':False, 'present':False, 'label':'Battery information unavailable',
                'detail':'Waiting for power information.', 'icon':'battery-missing-symbolic'}
    if not present:
        return {'available':True, 'present':False, 'label':'Battery not detected',
                'detail':'No battery is reported by this device.', 'icon':'battery-missing-symbolic'}
    percent = max(0, min(100, round(percentage)))
    charging = state == 1
    detail = {1:'Charging', 2:'On battery', 3:'Empty', 4:'Fully charged',
              5:'Waiting to charge', 6:'Waiting to discharge'}.get(state, 'Battery')
    if seconds > 0 and state in (1,2):
        minutes = max(1, seconds//60)
        duration = f'{minutes//60}h {minutes%60}m' if minutes >= 60 else f'{minutes}m'
        detail += ' · '+duration+(' until full' if charging else ' remaining')
    level = min(100, ((percent+5)//10)*10)
    return {'available':True,'present':True,'label':f'{percent}%', 'detail':detail,
            'icon':f'battery-level-{level}'+('-charging' if charging else '')+'-symbolic'}

class Services:
    def __init__(self, changed, *, network=True, audio=True):
        self.changed = changed
        self.closed = False
        self.cancel = Gio.Cancellable()
        self.nm = None
        self.power = None
        self.battery = None
        self.error = ''
        self.power_busy = False
        self.power_pending = None
        self.audio_enabled = audio
        self.audio = {'available':False, 'volume':0, 'muted':False}
        self.volume_busy = False
        self.volume_again = False
        self.commands = Commands()
        self.handlers = []
        self.monitor = None
        self.monitor_retry = 0
        self.monitor_attempts = 0
        self.audio_refresh_timer = 0
        self.battery_data = battery_state(False, 0, 0, 0, available=False)
        if network:
            NM.Client.new_async(self.cancel, self._network_ready)
        self._proxy('org.freedesktop.UPower', '/org/freedesktop/UPower/devices/DisplayDevice',
                    'org.freedesktop.UPower.Device', 'battery')
        self._proxy('net.hadess.PowerProfiles', '/net/hadess/PowerProfiles',
                    'net.hadess.PowerProfiles', 'power')
        if audio:
            self.refresh_audio()
            self._audio_monitor()

    def emit(self):
        if not self.closed:
            self.changed()

    def _proxy(self, name, path, interface, key, *, activate=True):
        def ready(_source, result):
            try:
                proxy = Gio.DBusProxy.new_for_bus_finish(result)
                if self.closed:
                    return
                setattr(self, key, proxy)
                self.handlers.append((proxy, proxy.connect('g-properties-changed', self._hardware_changed)))
                self.handlers.append((proxy, proxy.connect('notify::g-name-owner', self._hardware_changed)))
                self._hardware_changed()
            except GLib.Error as error:
                if not self.closed:
                    if activate:
                        # A failed service activation must not discard the name
                        # watch. Keep a passive proxy so an absent/disabled
                        # service can recover without another manual Refresh.
                        # One fallback attempt; no timer or background retry.
                        self._proxy(name, path, interface, key, activate=False)
                    else:
                        self.error = error.message
                        self._hardware_changed()
        flags = Gio.DBusProxyFlags.NONE if activate else Gio.DBusProxyFlags.DO_NOT_AUTO_START_AT_CONSTRUCTION
        Gio.DBusProxy.new_for_bus(Gio.BusType.SYSTEM, flags,
                                 None, name, path, interface, self.cancel, ready)

    def _hardware_changed(self, *_):
        state = value(self.battery, 'State', 0)
        self.battery_data = battery_state(value(self.battery, 'IsPresent'),
            value(self.battery, 'Percentage'), state,
            value(self.battery, 'TimeToFull' if state == 1 else 'TimeToEmpty', 0),
            available=bool(self.battery and self.battery.get_name_owner()))
        self.emit()

    def _network_ready(self, _source, result):
        try:
            client = NM.Client.new_finish(result)
            if self.closed:
                return
            self.nm = client
            for name in ('notify::state','notify::primary-connection','notify::wireless-enabled',
                         'notify::wireless-hardware-enabled','notify::nm-running','device-added','device-removed'):
                self.handlers.append((client, client.connect(name, lambda *_: self.emit())))
            self.emit()
        except GLib.Error as error:
            if not self.closed:
                self.error = error.message
                self.emit()

    def network(self):
        if not self.nm or not self.nm.get_nm_running():
            return {'label':'Network unavailable','detail':'NetworkManager is not available',
                    'icon':'network-offline-symbolic','wifi':False,'enabled':False,'hardware':False}
        active = self.nm.get_primary_connection()
        kind = active.get_connection_type() if active else ''
        connected = self.nm.get_state() >= NM.State.CONNECTED_LOCAL
        detail = {NM.State.CONNECTED_GLOBAL:'Connected', NM.State.CONNECTED_SITE:'Local network',
            NM.State.CONNECTED_LOCAL:'Local connection',NM.State.CONNECTING:'Connecting…'}.get(self.nm.get_state(), 'Not connected')
        return {'label':active.get_id() if active else 'Network', 'detail':detail,
            'icon':('network-wireless-signal-excellent-symbolic' if kind == '802-11-wireless' else 'network-wired-symbolic') if connected else 'network-offline-symbolic',
            'wifi':any(d.get_device_type() == NM.DeviceType.WIFI for d in self.nm.get_devices()),
            'enabled':self.nm.wireless_get_enabled(), 'hardware':self.nm.wireless_hardware_get_enabled()}

    def set_wifi(self, enabled):
        if not self.nm:
            return
        self.error = ''
        connection = self.nm.get_dbus_connection()
        def complete(bus, result):
            try:
                bus.call_finish(result)
            except GLib.Error as error:
                self.error = 'Wi-Fi: '+error.message
            self.emit()
        connection.call('org.freedesktop.NetworkManager', '/org/freedesktop/NetworkManager',
            'org.freedesktop.DBus.Properties', 'Set', GLib.Variant('(ssv)',
            ('org.freedesktop.NetworkManager','WirelessEnabled',GLib.Variant('b',enabled))),
            None, Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION, 30000, self.cancel, complete)

    def profiles(self):
        if not self.power or not self.power.get_name_owner():
            return []
        return list(dict.fromkeys(p['Profile'] for p in value(self.power, 'Profiles', [])
            if p.get('Profile') in ('power-saver','balanced','performance')))

    def set_profile(self, name):
        if self.closed or name not in self.profiles():
            return
        if self.power_busy:
            self.power_pending = name
            return
        self.power_busy = True
        self.error = ''
        self.emit()
        def complete(proxy, result):
            try:
                proxy.call_finish(result)
                self.error = ''
            except GLib.Error as error:
                self.error = 'Power mode: '+error.message
            self.power_busy = False
            if self.closed:
                return
            self.emit()
            pending, self.power_pending = self.power_pending, None
            if pending and pending != value(self.power, 'ActiveProfile', ''):
                self.set_profile(pending)
        self.power.call('org.freedesktop.DBus.Properties.Set', GLib.Variant('(ssv)',
            ('net.hadess.PowerProfiles','ActiveProfile',GLib.Variant('s',name))),
            Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION,30000,self.cancel,complete)

    def run(self, args, done):
        self.commands.run(args, done)

    def refresh_audio(self):
        if self.closed or not self.audio_enabled:
            return
        if self.monitor is None and not self.monitor_retry:
            self._audio_monitor()
        if self.volume_busy:
            self.volume_again = True
            return
        self.volume_busy = True
        def finish(output, real_output):
            self.volume_busy = False
            match = re.search(r'^Volume:\s+([0-9.]+)', output or '')
            if match and real_output:
                self.audio = {'available':True, 'volume':min(100,round(float(match[1])*100)), 'muted':'[MUTED]' in output}
            else:
                self.audio = {'available':False,'volume':0,'muted':False}
            self.emit()
            if self.volume_again:
                self.volume_again = False
                self.refresh_audio()
        def received(output, _error):
            if not output:
                finish(None, False)
                return
            def inspected(details, _error):
                # PipeWire's fallback null sink accepts no-op volume changes.
                # Present it as unavailable instead of a working sound device.
                real = bool(details and 'node.name' in details and not re.search(r'node.name\s*=\s*"auto_null"', details))
                finish(output, real)
            self.run(['wpctl','inspect','@DEFAULT_AUDIO_SINK@'],inspected)
        self.run(['wpctl','get-volume','@DEFAULT_AUDIO_SINK@'],received)

    def _audio_monitor(self):
        if self.closed or not self.audio_enabled or self.monitor is not None:
            return
        try:
            launcher = Gio.SubprocessLauncher.new(Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE)
            launcher.setenv('LC_ALL', 'C', True)
            self.monitor = launcher.spawnv(['pactl','subscribe'])
            stream = Gio.DataInputStream.new(self.monitor.get_stdout_pipe())
            def line_ready(reader, result):
                try:
                    line, length = reader.read_line_finish_utf8(result)
                    if self.closed:
                        return
                    if line is None:
                        self._audio_monitor_ended()
                        return
                    self.monitor_attempts = 0
                    if length < 4096 and (' on sink' in line or ' on server' in line):
                        if not self.audio_refresh_timer:
                            self.audio_refresh_timer = GLib.timeout_add(60, refresh)
                    reader.read_line_async(GLib.PRIORITY_DEFAULT,self.cancel,line_ready)
                except GLib.Error:
                    self._audio_monitor_ended()
            def refresh():
                self.audio_refresh_timer = 0
                self.refresh_audio()
                return False
            stream.read_line_async(GLib.PRIORITY_DEFAULT,self.cancel,line_ready)
        except GLib.Error:
            self._audio_monitor_ended()

    def _audio_monitor_ended(self):
        if self.monitor:
            self.monitor.force_exit()
        self.monitor = None
        if self.closed:
            return
        self.audio = {'available':False,'volume':0,'muted':False}
        self.emit()
        # Bounded recovery after an audio-service restart; never idle polling.
        if self.monitor_attempts < 3 and not self.monitor_retry:
            self.monitor_attempts += 1
            def retry():
                self.monitor_retry = 0
                self._audio_monitor()
                self.refresh_audio()
                return False
            self.monitor_retry = GLib.timeout_add_seconds(2*self.monitor_attempts,retry)

    def set_volume(self, volume):
        self.run(['wpctl','set-volume','-l','1.0','@DEFAULT_AUDIO_SINK@',f'{max(0,min(100,round(volume)))}%'],
                 self._audio_action_done)

    def toggle_mute(self):
        self.run(['wpctl','set-mute','@DEFAULT_AUDIO_SINK@','toggle'],self._audio_action_done)

    def _audio_action_done(self, output, error):
        self.error = ('Sound: '+(error or 'The audio service did not accept the change.')) if output is None else ''
        self.refresh_audio()

    def close(self):
        self.closed = True
        self.power_pending = None
        self.cancel.cancel()
        for obj, ident in self.handlers:
            obj.disconnect(ident)
        self.handlers.clear()
        if self.audio_refresh_timer:
            GLib.source_remove(self.audio_refresh_timer)
        if self.monitor_retry:
            GLib.source_remove(self.monitor_retry)
        self.commands.close()
        if self.monitor:
            self.monitor.force_exit()
