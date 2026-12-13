"""Home's existing actions on SaffronCore's own native session bus name."""
from gi.repository import Gio

class ShellAPI:
    def __init__(self, bus, guard, actions):
        self.bus, self.guard, self.actions = bus, guard, actions
        xml = '<node><interface name="org.saffroncore.Shell">'+''.join(
            f'<method name="{method}"/>' for method in actions)+'</interface></node>'
        self.info = Gio.DBusNodeInfo.new_for_xml(xml)
        self.registration = bus.register_object('/org/saffroncore/Shell',self.info.interfaces[0],self.method,None,None)
        self.owner = Gio.bus_own_name_on_connection(bus,'org.saffroncore.Shell',Gio.BusNameOwnerFlags.NONE,None,None)

    def method(self,_bus,_sender,_path,_interface,name,_parameters,invocation):
        def accepted():
            self.actions[name]()
            invocation.return_value(None)
        self.guard(accepted,lambda:invocation.return_dbus_error('org.saffroncore.Shell.Unavailable','The desktop is locked or unavailable'))

    def close(self):
        self.bus.unregister_object(self.registration)
        Gio.bus_unown_name(self.owner)
