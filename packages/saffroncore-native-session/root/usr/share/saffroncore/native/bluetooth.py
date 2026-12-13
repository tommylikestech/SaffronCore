"""Bounded on-demand BlueZ state and explicit actions for Home.

Original SaffronCore, GPL-3.0-or-later, 2026. System BlueZ owns bonding keys,
radio policy and connections. No root helper or persistent polling is added.
"""
from gi.repository import Gio, GLib
from bluetooth_agent import PairingAgent

ADAPTER, DEVICE, BATTERY = 'org.bluez.Adapter1', 'org.bluez.Device1', 'org.bluez.Battery1'
FIELDS = {
 ADAPTER: {'Alias','Address','Powered','Discovering','Discoverable','Pairable'},
 DEVICE: {'Alias','Address','Adapter','Paired','Connected','Trusted','Blocked','Icon','ServicesResolved'},
 BATTERY: {'Percentage'},
}
LIMIT = 128


def text(value, limit=160):
    return ''.join(c if c.isprintable() else ' ' for c in str(value or '')[:limit])


class Bluetooth:
    def __init__(self, changed, prompt, dismissed):
        self.changed, self.prompt, self.dismissed = changed, prompt, dismissed
        self.closed = False
        self.connection = self.agent = None
        self.owner = ''
        self.watch = self.render_source = self.scan_timer = self.owner_timer = 0
        self.subscriptions = []
        self.objects = {}
        self.operation = None
        self.loading = True
        self.error = ''
        self.limited = self.refreshing = self.refresh_again = self.agent_ready = False
        self.scan_path = self.scan_pending = ''
        self.scan_request = None
        self.close_done = None
        self.disconnecting = False
        self.cancel = Gio.Cancellable()
        # A hardware-gated BlueZ unit can leave D-Bus activation pending without
        # acquiring its name. Bound the initial UI wait; keep watching so a
        # later adapter/service arrival still recovers without reopening Home.
        self.owner_timer = GLib.timeout_add(5000, self.owner_wait_expired)
        # A private connection gives this panel its own discovery/agent lifetime.
        # Closing it also lets BlueZ release requests if a late callback races.
        Gio.DBusConnection.new_for_address('unix:path=/run/dbus/system_bus_socket',
            Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,
            None, self.cancel, self.bus_ready)

    @property
    def available(self): return bool(self.owner and not self.loading and not self.closed)

    def owner_wait_expired(self):
        self.owner_timer = 0
        if not self.closed and not self.owner and self.loading:
            self.loading = False
            self.error = 'Bluetooth is unavailable. Connect a supported adapter or check the Bluetooth service.'
            self.schedule()
        return GLib.SOURCE_REMOVE

    @property
    def allowed(self):
        return self.operation['path'] if self.operation and self.operation['kind'] in ('Pair','Connect') else ''

    def bus_ready(self, _source, result):
        try: connection = Gio.DBusConnection.new_for_address_finish(result)
        except GLib.Error:
            if not self.closed:
                self.loading = False; self.error = 'The system Bluetooth service is unavailable.'; self.schedule()
            return
        if self.closed:
            connection.close(None, None, None); return
        self.connection = connection
        self.agent = PairingAgent(connection, lambda:self.owner, lambda:self.allowed,
            self.prompt, self.dismissed, self.confirmation_expired)
        self.watch = Gio.bus_watch_name_on_connection(connection, 'org.bluez',
            Gio.BusNameWatcherFlags.AUTO_START, self.appeared, self.vanished)

    def appeared(self, _connection, _name, owner):
        if self.closed: return
        self.clear_owner(); self.owner = owner; self.loading = True; self.error = ''
        for interface, path in (('org.freedesktop.DBus.ObjectManager','/'), ('org.freedesktop.DBus.Properties',None)):
            self.subscriptions.append(self.connection.signal_subscribe(owner,interface,None,path,None,
                Gio.DBusSignalFlags.NONE,self.signal))
        self.refresh()
        def registered(_value, error):
            self.agent_ready = error is None
            if error: self.error = 'Bluetooth pairing could not be initialized. Close and reopen this page.'
            self.schedule()
        self.call('/org/bluez','org.bluez.AgentManager1','RegisterAgent',
            GLib.Variant('(os)',(PairingAgent.PATH,'KeyboardDisplay')),registered)

    def clear_owner(self):
        if self.owner_timer: GLib.source_remove(self.owner_timer); self.owner_timer = 0
        for ident in self.subscriptions: self.connection.signal_unsubscribe(ident)
        self.subscriptions.clear()
        if self.scan_timer: GLib.source_remove(self.scan_timer); self.scan_timer = 0
        self.scan_path = self.scan_pending = ''
        # Owner loss ends that daemon's discovery session. A late reply still
        # targets the captured unique owner, never a replacement service.
        self.scan_request = None
        self.objects.clear(); self.operation = None
        self.agent_ready = self.refreshing = self.refresh_again = False
        if self.agent: self.agent.reset()
        self.owner = ''

    def vanished(self, *_):
        if self.closed: return
        self.clear_owner(); self.loading = False
        self.error = 'Bluetooth is unavailable. A supported adapter and the Bluetooth service are required.'
        self.schedule()

    def schedule(self):
        if not self.closed and not self.render_source:
            def deliver():
                self.render_source = 0
                if not self.closed: self.changed()
                return GLib.SOURCE_REMOVE
            self.render_source = GLib.timeout_add(80, deliver)

    def call(self, path, interface, method, arguments, done, timeout=10000, owner=None):
        destination = owner or self.owner
        if not self.connection or not destination:
            if done: done(None, 'Bluetooth service unavailable')
            return
        def finished(connection, result):
            try: value, error = connection.call_finish(result), None
            except GLib.Error as exception: value, error = None, Gio.DBusError.get_remote_error(exception) or 'Unavailable'
            if done and not self.closed and destination == self.owner: done(value, error)
        self.connection.call(destination,path,interface,method,arguments,None,
            Gio.DBusCallFlags.NO_AUTO_START,timeout,None,finished)

    def filtered(self, interfaces):
        result = {}
        for name, fields in FIELDS.items():
            if name not in interfaces: continue
            result[name] = {key:(text(value) if isinstance(value,str) else value)
                for key,value in interfaces[name].items() if key in fields}
        return result

    def refresh(self):
        if self.closed or not self.owner: return
        if self.refreshing:
            self.refresh_again = True; return
        self.refreshing = True
        def finished(value, error):
            self.refreshing = self.loading = False
            if error or not value or value.get_size() > 2*1024*1024:
                self.error = 'Could not read Bluetooth devices. Try Refresh.'
            else:
                objects = value.unpack()[0]; selected = {}
                self.limited = False
                for path, interfaces in objects.items():
                    filtered = self.filtered(interfaces)
                    if not filtered: continue
                    if len(selected) >= LIMIT: self.limited = True; break
                    selected[path] = filtered
                self.objects = selected
            self.validate_operation(); self.schedule()
            if self.refresh_again:
                self.refresh_again = False; self.refresh()
        self.call('/','org.freedesktop.DBus.ObjectManager','GetManagedObjects',None,finished)

    def signal(self, _connection, sender, path, interface, name, parameters):
        if self.closed or sender != self.owner or parameters.get_size() > 256*1024: return
        values = parameters.unpack()
        if interface == 'org.freedesktop.DBus.ObjectManager':
            target, value = values
            if name == 'InterfacesAdded':
                selected = self.filtered(value)
                if not selected: return
                if target not in self.objects and len(self.objects) >= LIMIT:
                    self.limited = True; self.schedule(); return
                self.objects.setdefault(target,{}).update(selected)
            elif name == 'InterfacesRemoved':
                for removed in value: self.objects.get(target,{}).pop(removed,None)
                if not self.objects.get(target): self.objects.pop(target,None)
        elif name == 'PropertiesChanged':
            kind, changed, invalidated = values
            if kind not in FIELDS or path not in self.objects: return
            selected = self.filtered({kind:changed})[kind]
            current = self.objects[path].setdefault(kind,{})
            current.update(selected)
            for key in invalidated: current.pop(key,None)
            if any(key in FIELDS[kind] for key in invalidated): self.refresh()
            if not selected and not invalidated: return
        else: return
        self.validate_operation(); self.schedule()

    def validate_operation(self):
        if self.operation and self.operation['path'] not in self.objects:
            self.operation = None; self.agent.reset()
            self.error = 'The Bluetooth device was removed. Check its current status.'
        scan=self.scan_path or self.scan_pending
        if scan and not (self.find(scan,ADAPTER) or {}).get('Powered'):
            self.stop_scan()

    def adapters(self):
        return [(path,interfaces[ADAPTER]) for path,interfaces in self.objects.items() if ADAPTER in interfaces][:16]

    def devices(self, adapter):
        return [(path,{**interfaces[DEVICE],**interfaces.get(BATTERY,{})})
            for path,interfaces in self.objects.items() if DEVICE in interfaces and interfaces[DEVICE].get('Adapter')==adapter]

    def find(self, path, kind): return self.objects.get(path,{}).get(kind)

    def action(self, path, interface, method, arguments=None, timeout=10000):
        if not self.available or self.operation or not self.find(path,interface): return
        if method in ('Pair','Connect') and not self.agent_ready:
            self.error = 'Pairing is not ready. Close and reopen Bluetooth settings.'; self.schedule(); return
        self.error = ''; operation = {'kind':method,'path':path}; self.operation = operation
        self.schedule()
        def finished(_value, error):
            if self.operation is not operation: return
            self.operation = None; self.agent.reset()
            if error:
                if method in ('Pair','Connect'):
                    self.call(path,DEVICE,'CancelPairing' if method=='Pair' else 'Disconnect',None,None)
                messages = {
                    'org.bluez.Error.AuthenticationCanceled':'Pairing was canceled.',
                    'org.bluez.Error.AuthenticationRejected':'Pairing was not approved.',
                    'org.bluez.Error.AuthenticationFailed':'Pairing failed. Check the code and try again.',
                    'org.bluez.Error.AuthenticationTimeout':'Pairing timed out. Put the device in pairing mode and retry.',
                    'org.bluez.Error.NotReady':'The Bluetooth adapter is off or unavailable.',
                    'org.bluez.Error.NotAuthorized':'This Bluetooth action was not authorized.',
                }
                self.error = messages.get(error,'The Bluetooth action could not finish. Check the device and try again.')
            self.refresh(); self.schedule()
        self.call(path,interface,method,arguments,finished,timeout)

    def device_action(self, path, method):
        if method not in ('Pair','Connect','Disconnect'): return
        self.action(path,DEVICE,method,timeout=90000 if method=='Pair' else 25000)

    def set_property(self, path, interface, key, value):
        allowed = {ADAPTER:{'Powered'}, DEVICE:{'Trusted','Blocked'}}
        if key not in allowed.get(interface,set()) or type(value) is not bool: return
        if not self.available or self.operation or not self.find(path,interface): return
        operation={'kind':'Set','path':path}; self.operation=operation; self.error=''; self.schedule()
        def finished(_value,error):
            if self.operation is not operation: return
            self.operation=None
            if error: self.error='Could not change Bluetooth settings. Check the radio switch and permissions.'
            self.refresh();self.schedule()
        self.call(path,'org.freedesktop.DBus.Properties','Set',
            GLib.Variant('(ssv)',(interface,key,GLib.Variant('b',value))),finished)

    def forget(self, adapter, path):
        device=self.find(path,DEVICE)
        if not device or device.get('Adapter') != adapter: return
        self.action(adapter,ADAPTER,'RemoveDevice',GLib.Variant('(o)',(path,)))

    def scan(self, adapter):
        if not self.available or self.operation or self.scan_request: return
        properties=self.find(adapter,ADAPTER)
        if not properties or not properties.get('Powered'): return
        self.error='';self.scan_pending=adapter;self.schedule()
        request={'path':adapter,'owner':self.owner,'starting':True,'stopping':False,'canceled':False}
        self.scan_request=request
        def started(_value,error):
            request['starting']=False
            if error:
                if self.scan_request is request and not request['canceled'] and not self.closed:
                    self.error='Could not search for Bluetooth devices. Check the adapter and try again.'
                self.finish_scan(request)
                return
            if self.scan_request is not request or request['canceled'] or self.closed or request['owner']!=self.owner:
                self.stop_request(request);return
            self.scan_pending='';self.scan_path=adapter
            self.scan_timer=GLib.timeout_add_seconds(30,self.stop_scan)
            self.schedule()
        self.discovery_call(request,'StartDiscovery',started)

    def discovery_call(self,request,method,done):
        # Discovery teardown must still run after the UI closes. Await the
        # start reply before stopping: BlueZ can otherwise finish starting
        # after StopDiscovery or the client's disconnect has been processed.
        def finished(connection,result):
            try:value,error=connection.call_finish(result),None
            except GLib.Error:value,error=None,'Unavailable'
            done(value,error)
        self.connection.call(request['owner'],request['path'],ADAPTER,method,None,None,
            Gio.DBusCallFlags.NO_AUTO_START,5000,None,finished)

    def finish_scan(self,request):
        if self.scan_request is request:
            self.scan_request=None;self.scan_path=self.scan_pending=''
            if self.scan_timer:GLib.source_remove(self.scan_timer);self.scan_timer=0
            self.schedule()
        self.close_connection()

    def stop_request(self,request):
        if request['starting'] or request['stopping']:return
        request['stopping']=True
        self.discovery_call(request,'StopDiscovery',lambda *_:self.finish_scan(request))

    def stop_scan(self):
        if self.scan_timer: GLib.source_remove(self.scan_timer); self.scan_timer=0
        self.scan_path=self.scan_pending=''
        if self.scan_request:
            self.scan_request['canceled']=True;self.stop_request(self.scan_request)
        self.schedule();return GLib.SOURCE_REMOVE

    def cancel_operation(self):
        operation=self.operation
        if not operation or operation['kind'] not in ('Pair','Connect'): return
        self.operation=None;self.agent.reset()
        method='CancelPairing' if operation['kind']=='Pair' else 'Disconnect'
        self.call(operation['path'],DEVICE,method,None,None)
        self.error='Pairing canceled.' if method=='CancelPairing' else 'Connection canceled.'
        self.refresh();self.schedule()

    def confirmation_expired(self):
        if self.closed:return
        self.cancel_operation()
        self.error='Pairing confirmation expired. Try again when both devices are ready.'
        self.schedule()

    def close(self,done=None):
        if self.closed:return
        self.close_done=done
        self.cancel_operation();self.stop_scan()
        if self.agent_ready:self.call('/org/bluez','org.bluez.AgentManager1','UnregisterAgent',GLib.Variant('(o)',(PairingAgent.PATH,)),None)
        self.closed=True;self.cancel.cancel()
        if self.watch:Gio.bus_unwatch_name(self.watch);self.watch=0
        if self.render_source:GLib.source_remove(self.render_source);self.render_source=0
        # Keep the in-flight discovery token until its ordered cleanup finishes.
        request=self.scan_request
        self.clear_owner();self.scan_request=request
        if self.agent:self.agent.close();self.agent=None
        self.close_connection()

    def close_connection(self):
        if not self.closed or self.scan_request or self.disconnecting:return
        self.disconnecting=True
        def completed(connection=None,result=None):
            if connection:
                try:connection.close_finish(result)
                except GLib.Error:pass
            if self.close_done:
                done,self.close_done=self.close_done,None;done()
        if self.connection and not self.connection.is_closed():
            def flushed(connection, result):
                try: connection.flush_finish(result)
                except GLib.Error: pass
                connection.close(None,completed)
            self.connection.flush(None,flushed)
        else:completed()
