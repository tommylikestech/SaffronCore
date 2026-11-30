import json
from gi.repository import Gio, GLib
bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
result=bus.call_sync('org.gnome.Shell','/org/saffroncore/TestProbe','org.saffroncore.TestProbe','Read',None,GLib.VariantType('(s)'),Gio.DBusCallFlags.NONE,3000,None)
print(json.dumps(json.loads(result.unpack()[0]),indent=2))
