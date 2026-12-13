"""On-demand systemd-timedated adapter. No root helper or authorization override.

Original SaffronCore code, GPL-3.0-or-later, 2026.
"""
import re
from gi.repository import Gio,GLib

NAME='org.freedesktop.timedate1'
PATH='/org/freedesktop/timedate1'
FIELDS={'Timezone','LocalRTC','CanNTP','NTP'}


class ClockService:
    def __init__(self,changed):
        self.changed=changed;self.connection=None;self.closed=False
        self.properties={};self.zones=[];self.error='';self.operation=None
        self.loading=True;self.reading=False;self.read_again=False
        self.zone_reading=False;self.signal_id=self.render_source=0
        self.cancel=Gio.Cancellable()
        Gio.bus_get(Gio.BusType.SYSTEM,self.cancel,self.ready)

    @property
    def available(self):return bool(self.connection and self.properties and not self.closed)

    def ready(self,_source,result):
        try:connection=Gio.bus_get_finish(result)
        except GLib.Error:
            if not self.closed:
                self.loading=False;self.error='Date and time settings are unavailable.';self.schedule()
            return
        if self.closed:return
        self.connection=connection
        self.signal_id=connection.signal_subscribe(NAME,'org.freedesktop.DBus.Properties',
            'PropertiesChanged',PATH,NAME,Gio.DBusSignalFlags.NONE,self.changed_properties)
        self.refresh()

    def schedule(self):
        if self.closed or self.render_source:return
        def deliver():
            self.render_source=0
            if not self.closed:self.changed()
            return False
        self.render_source=GLib.idle_add(deliver)

    def changed_properties(self,_connection,_sender,_path,_interface,_name,parameters):
        if not self.closed and parameters.get_size()<65536:self.refresh()

    def read(self,interface,method,args,done):
        def finished(connection,result):
            try:value,error=connection.call_finish(result),None
            except GLib.Error:value,error=None,'Unavailable'
            if not self.closed:done(value,error)
        self.connection.call(NAME,PATH,interface,method,args,None,
            Gio.DBusCallFlags.NONE,5000,self.cancel,finished)

    def refresh(self,clear_error=False):
        if self.closed or not self.connection:return
        if clear_error:self.error=''
        if self.reading:self.read_again=True;return
        self.reading=True
        def properties(value,error):
            self.loading=self.reading=False
            if error or not value or value.get_size()>65536:
                self.properties={};self.error='Could not read date and time settings. Try Refresh.'
            else:self.properties={k:v for k,v in value.unpack()[0].items() if k in FIELDS}
            self.schedule()
            if self.read_again:self.read_again=False;self.refresh()
        self.read('org.freedesktop.DBus.Properties','GetAll',GLib.Variant('(s)',(NAME,)),properties)
        if not self.zones and not self.zone_reading:
            self.zone_reading=True
            def zones(value,error):
                self.zone_reading=False
                if not error and value and value.get_size()<=262144:
                    names=value.unpack()[0]
                    if len(names)<=2048:
                        self.zones=sorted({n for n in names if re.fullmatch(r'[A-Za-z0-9_+./-]{1,128}',n)
                            and not n.startswith('/') and '..' not in n})
                if not self.zones:self.error='The time-zone list is unavailable. Try Refresh.'
                self.schedule()
            self.read(NAME,'ListTimezones',None,zones)

    def set_timezone(self,zone):
        if zone in self.zones:self.action('SetTimezone',GLib.Variant('(sb)',(zone,True)))

    def set_ntp(self,enabled):
        if type(enabled) is bool and self.properties.get('CanNTP'):
            self.action('SetNTP',GLib.Variant('(bb)',(enabled,True)))

    def set_time(self,usec):
        if type(usec) is int and 0<=usec<=4102444799000000 and not self.properties.get('NTP',True):
            self.action('SetTime',GLib.Variant('(xbb)',(usec,False,True)))

    def action(self,method,arguments):
        if not self.available or self.operation:return
        operation=object();self.operation=operation;self.error='';self.schedule()
        application=Gio.Application.get_default()
        if application:application.hold()
        def finished(connection,result):
            error=None
            try:connection.call_finish(result)
            except GLib.Error as failure:error=Gio.DBusError.get_remote_error(failure) or 'Unavailable'
            if self.operation is operation:
                self.operation=None
                if not self.closed:
                    if error:
                        self.error=('Turn off automatic date & time before setting the clock.' if
                            error=='org.freedesktop.timedate1.AutomaticTimeSyncEnabled' else
                            'The change was not authorized.' if error in (
                            'org.freedesktop.DBus.Error.AccessDenied','org.freedesktop.PolicyKit1.Error.Failed',
                            'org.freedesktop.DBus.Error.AuthFailed') else
                            'The change could not be confirmed. Refresh to check the current setting.')
                    self.refresh();self.schedule()
            if application:application.release()
        # Established timedated and polkit own authorization and the actual write.
        # A timeout cannot be reported as proof that a dispatched write was undone.
        self.connection.call(NAME,PATH,NAME,method,arguments,None,
            Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION,120000,None,finished)

    def close(self):
        if self.closed:return
        self.closed=True;self.cancel.cancel()
        if self.signal_id:self.connection.signal_unsubscribe(self.signal_id);self.signal_id=0
        if self.render_source:GLib.source_remove(self.render_source);self.render_source=0
