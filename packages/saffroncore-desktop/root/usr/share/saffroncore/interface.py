"""Shared SaffronCore GTK surfaces; application-scoped, no global theme override."""
from pathlib import Path
import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gdk, Gtk


def apply(window):
    window.add_css_class('saffroncore-app')
    display = Gdk.Display.get_default()
    if not getattr(apply, '_loaded', False):
        css = Gtk.CssProvider()
        css.load_from_path(str(Path(__file__).with_name('interface.css')))
        Gtk.StyleContext.add_provider_for_display(display, css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        apply._loaded = True
