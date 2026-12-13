#!/usr/bin/python3
"""A controllable MPRIS fixture for the desktop test VM, not shipped with SaffronCore."""
import json
from pathlib import Path
from gi.repository import Gio, GLib

XML = '''<node><interface name="org.mpris.MediaPlayer2.Player">
<method name="PlayPause"/><method name="Next"/><method name="Previous"/>
<property name="PlaybackStatus" type="s" access="read"/>
<property name="Metadata" type="a{sv}" access="read"/>
<property name="CanControl" type="b" access="read"/><property name="CanPlay" type="b" access="read"/>
<property name="CanPause" type="b" access="read"/><property name="CanGoNext" type="b" access="read"/>
<property name="CanGoPrevious" type="b" access="read"/>
</interface></node>'''
bus = Gio.bus_get_sync(Gio.BusType.SESSION)
state = {'status':'Playing', 'next':0, 'previous':0, 'pause':0}

def method(_bus, _sender, _path, _interface, name, _parameters, invocation):
    if name == 'PlayPause':
        state['status'] = 'Paused' if state['status'] == 'Playing' else 'Playing'
        state['pause'] += 1
    elif name == 'Next':
        state['next'] += 1
    elif name == 'Previous':
        state['previous'] += 1
    Path('/var/tmp/saffroncore-media-actions.json').write_text(json.dumps(state))
    bus.emit_signal(None, '/org/mpris/MediaPlayer2', 'org.freedesktop.DBus.Properties', 'PropertiesChanged',
        GLib.Variant('(sa{sv}as)', ('org.mpris.MediaPlayer2.Player', {'PlaybackStatus': GLib.Variant('s', state['status']), 'Metadata': prop(None,None,None,None,'Metadata')}, [])))
    invocation.return_value(None)

def prop(_bus, _sender, _path, _interface, name):
    if name == 'PlaybackStatus':
        return GLib.Variant('s', state['status'])
    if name == 'Metadata':
        cover=Path.home()/'.cache/saffroncore-alpha-fixture'/('next.png' if state['next'] % 2 else 'cover.png')
        return GLib.Variant('a{sv}', {'xesam:title': GLib.Variant('s', 'A quieter afternoon' if state['next'] % 2 == 0 else 'Evening blue'), 'xesam:artist': GLib.Variant('as', ['SaffronCore media test']), 'mpris:artUrl':GLib.Variant('s',cover.as_uri())})
    return GLib.Variant('b', True)

info = Gio.DBusNodeInfo.new_for_xml(XML)
bus.register_object('/org/mpris/MediaPlayer2', info.interfaces[0], method, prop, None)
owner = Gio.bus_own_name_on_connection(bus, 'org.mpris.MediaPlayer2.SaffronCoreTest', Gio.BusNameOwnerFlags.NONE, None, None)
GLib.MainLoop().run()
