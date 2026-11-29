#!/usr/bin/python3
"""Ask SaffronCore: explicit browser search, never a shell-command executor."""
import sys
from urllib.parse import urlencode
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gio, Gtk


def search_url(query):
    query = query.strip()
    if not query or len(query) > 2000:
        raise ValueError('Enter a request of 1–2000 characters.')
    return 'https://duckduckgo.com/?' + urlencode({'q': query})


class Ask(Adw.Application):
    def __init__(self):
        super().__init__(application_id='org.saffroncore.Ask')
        self.connect('activate', self.activate)

    def activate(self, *_):
        window = Adw.ApplicationWindow(application=self, title='Ask SaffronCore', default_width=600, default_height=290)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        outer.append(Adw.HeaderBar())
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        for side in ('top', 'bottom', 'start', 'end'):
            getattr(body, 'set_margin_' + side)(28)
        body.append(Gtk.Label(label='Ask SaffronCore', xalign=0, css_classes=['title-1']))
        entry = Gtk.Entry(placeholder_text='What would you like to find or do?', hexpand=True)
        body.append(entry)
        message = Gtk.Label(label='Opens a DuckDuckGo search in your default browser.\nYour request is sent only when you choose Search.', wrap=True, xalign=0)
        body.append(message)
        def submit(*_):
            try:
                Gio.AppInfo.launch_default_for_uri(search_url(entry.get_text()), None)
            except Exception as error:
                message.set_text(str(error))
        button = Gtk.Button(label='Search in browser', css_classes=['suggested-action'])
        button.connect('clicked', submit); entry.connect('activate', submit)
        body.append(button); outer.append(body); window.set_content(outer)
        window.present(); entry.grab_focus()


if __name__ == '__main__':
    if len(sys.argv) > 1:
        Gio.AppInfo.launch_default_for_uri(search_url(' '.join(sys.argv[1:])), None)
    else:
        Ask().run([sys.argv[0]])
