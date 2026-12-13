"""On-demand BlueZ pairing agent. Original SaffronCore, GPL-3.0-or-later.

Only the current system BlueZ owner and an explicit local pairing/connection
may request consent. No default-agent registration, automatic confirmation,
credential logging, storage, background process or authorization override.
"""
from gi.repository import Gio, GLib

XML = '''<node><interface name="org.bluez.Agent1">
<method name="Release"/>
<method name="RequestPinCode"><arg type="o" direction="in"/><arg type="s" direction="out"/></method>
<method name="DisplayPinCode"><arg type="o" direction="in"/><arg type="s" direction="in"/></method>
<method name="RequestPasskey"><arg type="o" direction="in"/><arg type="u" direction="out"/></method>
<method name="DisplayPasskey"><arg type="o" direction="in"/><arg type="u" direction="in"/><arg type="q" direction="in"/></method>
<method name="RequestConfirmation"><arg type="o" direction="in"/><arg type="u" direction="in"/></method>
<method name="RequestAuthorization"><arg type="o" direction="in"/></method>
<method name="AuthorizeService"><arg type="o" direction="in"/><arg type="s" direction="in"/></method>
<method name="Cancel"/>
</interface></node>'''


class PairingAgent:
    PATH = '/org/saffroncore/Home/BluetoothAgent'

    def __init__(self, connection, owner, allowed, prompt, dismissed, expired=None):
        self.connection, self.owner, self.allowed = connection, owner, allowed
        self.prompt, self.dismissed = prompt, dismissed
        self.on_expired = expired
        self.pending = None
        self.timer = 0
        self.closed = False
        self.registration = connection.register_object(self.PATH,
            Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0], self.called, None, None)

    def called(self, _connection, sender, _path, _interface, method, parameters, invocation):
        if self.closed or not self.owner() or sender != self.owner():
            invocation.return_dbus_error('org.bluez.Error.Rejected', 'Unrecognized pairing service')
            return
        if method in ('Release', 'Cancel'):
            self.reset(); invocation.return_value(None)
            return
        values = parameters.unpack()
        if not values or values[0] != self.allowed():
            invocation.return_dbus_error('org.bluez.Error.Rejected', 'No matching user request')
            return
        if self.pending:
            invocation.return_dbus_error('org.bluez.Error.InProgress', 'Another confirmation is pending')
            return
        display = method in ('DisplayPinCode', 'DisplayPasskey')
        if display:
            invocation.return_value(None)
            self.prompt(method, values[0], values[1:], None)
            return
        self.pending = (invocation, method)
        self.timer = GLib.timeout_add_seconds(45, self.expired)
        self.prompt(method, values[0], values[1:], self.respond)

    def respond(self, accepted, value=None):
        if not self.pending: return
        invocation, method = self.pending
        self.pending = None
        if self.timer: GLib.source_remove(self.timer); self.timer = 0
        if not accepted:
            invocation.return_dbus_error('org.bluez.Error.Rejected', 'Pairing was not approved')
            return
        if method == 'RequestPinCode':
            if not isinstance(value, str) or not 1 <= len(value) <= 16 or not all(32 <= ord(c) <= 126 for c in value):
                invocation.return_dbus_error('org.bluez.Error.Rejected', 'Invalid PIN'); return
            invocation.return_value(GLib.Variant('(s)', (value,)))
        elif method == 'RequestPasskey':
            if not isinstance(value, str) or not 1 <= len(value) <= 6 or not value.isascii() or not value.isdigit():
                invocation.return_dbus_error('org.bluez.Error.Rejected', 'Invalid passkey'); return
            invocation.return_value(GLib.Variant('(u)', (int(value),)))
        else:
            invocation.return_value(None)

    def expired(self):
        self.timer = 0; self.reset()
        if self.on_expired:self.on_expired()
        return GLib.SOURCE_REMOVE

    def reset(self):
        self.respond(False)
        self.dismissed()

    def close(self):
        if self.closed: return
        self.closed = True; self.reset()
        self.connection.unregister_object(self.registration)
