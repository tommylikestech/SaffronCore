"""Native adapter for SaffronCore Productivity API 1 and standard MPRIS.

GPL-3.0-or-later, SaffronCore Project 2026. No shell commands from providers.
One shared model for all displays; bounded work, no player position polling.
"""
import logging
import math
import re
from gi.repository import Gio, GLib

PATH = '/org/saffroncore/Productivity'
IFACE = 'org.saffroncore.Productivity1'
PLAYER = 'org.mpris.MediaPlayer2.Player'
PLAYER_PATH = '/org/mpris/MediaPlayer2'
CONTROLS = re.compile(r'[\x00-\x1f\x7f-\x9f\u2028\u2029]')
API = '''<node><interface name="org.saffroncore.Productivity1">
<method name="Publish"><arg type="s" direction="in"/><arg type="s" direction="in"/>
<arg type="s" direction="in"/><arg type="s" direction="in"/>
<arg type="d" direction="in"/><arg type="a{ss}" direction="in"/></method>
<method name="Withdraw"><arg type="s" direction="in"/></method>
<signal name="ActionInvoked"><arg type="s"/><arg type="s"/></signal>
<property name="Version" type="u" access="read"/></interface></node>'''

def clean(value, limit=140):
    return CONTROLS.sub(' ', value[:limit]) if isinstance(value, str) else ''

def valid(fields):
    identifier, title, subtitle, icon, progress, actions = fields
    def token(value, maximum):
        return bool(re.fullmatch(r'[a-zA-Z0-9_.-]{1,'+str(maximum)+'}', value))
    def text(value, maximum, required=False):
        return len(value) <= maximum and not CONTROLS.search(value) and (not required or bool(value.strip()))
    return (token(identifier, 64) and text(title, 80, True) and text(subtitle, 140)
        and token(icon, 80) and math.isfinite(progress) and -1 <= progress <= 1
        and len(actions) <= 2 and all(token(key, 32) and text(label, 24, True) for key,label in actions.items()))

class Productivity:
    def __init__(self, bus, compositor, changed):
        self.bus, self.compositor, self.changed = bus, compositor, changed
        self.closed = False
        self.cancel = Gio.Cancellable()
        self.providers, self.players, self.pending_players = {}, {}, {}
        self.requests = []
        self.refresh = 0
        self.calls = 0
        self.info = Gio.DBusNodeInfo.new_for_xml(API)
        self.object_id = bus.register_object(PATH, self.info.interfaces[0], self.method,
            lambda *_: GLib.Variant('u', 1), None)
        self.name_id = Gio.bus_own_name_on_connection(bus, 'org.saffroncore.Productivity',
            Gio.BusNameOwnerFlags.NONE, None, None)
        self.subscription = bus.signal_subscribe('org.freedesktop.DBus', 'org.freedesktop.DBus',
            'NameOwnerChanged', '/org/freedesktop/DBus', None, Gio.DBusSignalFlags.NONE, self.owner_changed)
        def discovered(connection, result):
            try:
                names, = connection.call_finish(result).unpack()
                if not self.closed:
                    for name in names:
                        self.add_player(name)
            except GLib.Error:
                if not self.closed:
                    logging.warning('Media discovery unavailable')
        bus.call('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus',
            'ListNames', None, GLib.VariantType.new('(as)'), Gio.DBusCallFlags.NONE,
            3000, self.cancel, discovered)

    def queue(self, *_):
        if not self.closed and not self.refresh:
            def render():
                self.refresh = 0
                self.changed()
                return False
            self.refresh = GLib.timeout_add(100, render)

    def unlocked(self, action, rejected=lambda: None):
        # A fresh, read-only compositor snapshot for every externally requested
        # operation. Missing module, disconnected IPC and no outputs fail closed.
        def received(state):
            if not self.closed and isinstance(state,dict) and state.get('locked') is False and state.get('output-count', 0) > 0:
                action()
            else:
                rejected()
        if not self.compositor.call('saffroncore/session-state', done=received, failed=rejected):
            rejected()

    def method(self, _bus, sender, _path, _interface, name, parameters, invocation):
        fields = parameters.unpack()
        if name == 'Withdraw':
            self.providers.pop((sender, fields[0]), None)
            invocation.return_value(None)
            self.queue()
            return
        def reject(message):
            invocation.return_dbus_error(IFACE+'.Rejected', message)
        if not valid(fields):
            reject('Invalid activity fields')
            return
        if len(self.requests) >= 8:
            reject('Activity request limit reached')
            return
        request = {'owner':sender, 'active':True}
        self.requests.append(request)
        def finish():
            if request in self.requests:
                self.requests.remove(request)
            return request['active'] and not self.closed
        def denied():
            if finish():
                reject('The session is locked or unavailable')
        def publish():
            if not finish():
                return
            identifier, title, subtitle, icon, progress, actions = fields
            key = (sender, identifier)
            current = self.providers.get(key)
            now = GLib.get_monotonic_time()
            if current and now-current['updated'] < 100000:
                reject('Publish at most ten times per second')
            elif not current and (len(self.providers) >= 8 or sum(k[0] == sender for k in self.providers) >= 2):
                reject('Activity limit reached')
            else:
                self.providers[key] = dict(id=identifier, title=title, subtitle=subtitle,
                    icon=icon, progress=progress, actions=actions, owner=sender, updated=now)
                invocation.return_value(None)
                self.queue()
        self.unlocked(publish, denied)

    def invoke(self, key, action):
        def deliver():
            item = self.providers.get(key)
            if item and action in item['actions']:
                self.bus.emit_signal(item['owner'], PATH, IFACE, 'ActionInvoked',
                    GLib.Variant('(ss)', (item['id'], action)))
        self.unlocked(deliver)

    def owner_changed(self, _bus, _sender, _path, _interface, _signal, parameters):
        name, old, new = parameters.unpack()
        if old:
            self.remove_player(name)
        if new:
            self.add_player(name)
        else:
            for request in self.requests:
                if request['owner'] == name:
                    request['active'] = False
            keys = [key for key in self.providers if key[0] == name]
            for key in keys:
                del self.providers[key]
            if keys:
                self.queue()

    def add_player(self, name):
        if (not name.startswith('org.mpris.MediaPlayer2.') or name in self.players
            or name in self.pending_players or len(self.players)+len(self.pending_players) >= 16):
            return
        token = object()
        self.pending_players[name] = token
        def ready(_source, result):
            try:
                proxy = Gio.DBusProxy.new_finish(result)
            except GLib.Error:
                proxy = None
            current = self.pending_players.get(name) is token
            if current:
                self.pending_players.pop(name)
            if not current or self.closed or proxy is None or not proxy.get_name_owner():
                return
            proxy.set_default_timeout(3000)
            signal = proxy.connect('g-properties-changed', self.queue)
            self.players[name] = (proxy, signal)
            self.queue()
        Gio.DBusProxy.new(self.bus, Gio.DBusProxyFlags.DO_NOT_AUTO_START | Gio.DBusProxyFlags.GET_INVALIDATED_PROPERTIES,
            None, name, PLAYER_PATH, PLAYER, self.cancel, ready)

    def remove_player(self, name):
        self.pending_players.pop(name, None)
        player = self.players.pop(name, None)
        if player:
            player[0].disconnect(player[1])
            self.queue()

    def media(self):
        result = []
        for name, (proxy, _signal) in self.players.items():
            def value(key, default):
                item = proxy.get_cached_property(key)
                return item.unpack() if item is not None else default
            status = value('PlaybackStatus', '')
            if status not in ('Playing', 'Paused'):
                continue
            metadata = value('Metadata', {})
            if not isinstance(metadata, dict):
                metadata = {}
            artists = metadata.get('xesam:artist', [])
            if not isinstance(artists, list):
                artists = []
            can = value('CanControl', False) is True
            result.append(dict(key=name, proxy=proxy, title=clean(metadata.get('xesam:title'),80) or 'Media',
                subtitle=', '.join(clean(x,70) for x in artists[:2]), status=status,
                artwork=clean(metadata.get('mpris:artUrl'),2048),
                play=can and value('CanPause' if status == 'Playing' else 'CanPlay',False) is True,
                next=can and value('CanGoNext',False) is True,
                previous=can and value('CanGoPrevious',False) is True))
        return sorted(result,key=lambda item: item['status'] != 'Playing')

    def media_command(self, name, method):
        ability = {'PlayPause':'play','Next':'next','Previous':'previous'}.get(method)
        if not ability or self.calls >= 4:
            return
        def send():
            item = next((item for item in self.media() if item['key'] == name), None)
            if not item or not item[ability] or self.calls >= 4:
                return
            self.calls += 1
            def finished(proxy, result):
                self.calls -= 1
                try:
                    proxy.call_finish(result)
                except GLib.Error:
                    if not self.closed:
                        logging.warning('Media player did not respond to %s',method)
            item['proxy'].call(method, None, Gio.DBusCallFlags.NO_AUTO_START, 3000, self.cancel, finished)
        self.unlocked(send)

    def close(self):
        self.closed = True
        self.cancel.cancel()
        if self.refresh:
            GLib.source_remove(self.refresh)
        self.bus.signal_unsubscribe(self.subscription)
        self.bus.unregister_object(self.object_id)
        Gio.bus_unown_name(self.name_id)
        for name in list(self.players):
            self.remove_player(name)
        self.pending_players.clear()
        self.providers.clear()
        self.requests.clear()
