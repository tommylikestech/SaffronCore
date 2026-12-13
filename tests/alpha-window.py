import gi,sys
gi.require_version('Gtk','4.0')
from gi.repository import Gtk
app=Gtk.Application(application_id='org.saffroncore.AlphaWindowQA')
def activate(app):
    window=Gtk.ApplicationWindow(application=app,title='Alpha ordinary app',default_width=450,default_height=300)
    window.set_child(Gtk.Label(label='Disposable test application'))
    if '--fullscreen' in sys.argv:window.fullscreen()
    window.present()
app.connect('activate',activate);app.run(['alpha-window'])
