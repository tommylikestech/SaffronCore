"""Primary XKB layout controls using Debian's existing keyboard definitions.

GPL-3.0-or-later, SaffronCore Project 2026.
"""
from functools import lru_cache
import gettext
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from gi.repository import Adw, Gio, GLib, Gtk


@lru_cache(maxsize=1)
def catalog():
    path = Path('/usr/share/X11/xkb/rules/evdev.xml')
    with path.open('rb') as stream:
        data = stream.read(4*1024*1024+1)
    if len(data) > 4*1024*1024:
        raise ValueError('Keyboard catalog exceeds 4 MiB')
    root = ET.fromstring(data)
    translate = gettext.translation('xkeyboard-config', fallback=True).gettext
    result = {}
    count = 0
    def item(node):
        name = node.findtext('configItem/name', '')
        label = node.findtext('configItem/description', name)
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,128}', name):
            raise ValueError('Invalid keyboard definition identifier')
        return name, translate(label)[:256]
    for node in root.findall('layoutList/layout'):
        name, label = item(node)
        # evdev also advertises a user-defined "custom" layout even when its
        # symbols file has never been installed. Do not offer an unusable entry.
        if not (Path('/usr/share/X11/xkb/symbols')/name).is_file():
            continue
        variants = [('', 'Standard')]
        for variant in node.findall('variantList/variant'):
            variants.append(item(variant))
        count += len(variants)
        if count > 4096:
            raise ValueError('Too many keyboard definitions')
        result[name] = (label, tuple(variants))
    if 'us' not in result:
        raise ValueError('Keyboard catalog has no default layout')
    return result


def primary(sources):
    name = next((name for kind, name in sources if kind == 'xkb'), 'us')
    layout, _, variant = name.partition('+')
    return layout, variant


def with_primary(sources, layout, variant):
    """Change only the primary XKB source; retain other sources and their data."""
    result = list(sources)
    selected = ('xkb', layout + ('+'+variant if variant else ''))
    first = next((i for i, (kind, _) in enumerate(result) if kind == 'xkb'), None)
    if first is None:
        result.insert(0, selected)
    elif selected in result:
        index = result.index(selected)
        result[first], result[index] = result[index], result[first]
    else:
        result[first] = selected
    return result


class LayoutGroup(Adw.PreferencesGroup):
    def __init__(self):
        super().__init__(title='Keyboard layout',
            description='Applies immediately to typing and password entry. Other saved input sources are retained.')
        self.closed = False
        self.updating = False
        self.handlers = []
        self.pending = 0
        self.layout_choices = None
        self.variant_choices = None
        self.settings = Gio.Settings.new('org.gnome.desktop.input-sources')
        self.layout = Adw.ComboRow(title='Layout', use_subtitle=True,
                                  enable_search=True, use_markup=False)
        self.variant = Adw.ComboRow(title='Variant', use_subtitle=True,
                                   enable_search=True, use_markup=False)
        for row in (self.layout, self.variant):
            row.set_expression(Gtk.PropertyExpression.new(Gtk.StringObject, None, 'string'))
            row.set_search_match_mode(Gtk.StringFilterMatchMode.SUBSTRING)
        self.add(self.layout)
        self.add(self.variant)
        self.notice = Gtk.Label(wrap=True, xalign=0)
        self.notice.add_css_class('caption')
        self.add(self.notice)
        try:
            self.definitions = catalog()
        except (OSError, ValueError, ET.ParseError):
            self.definitions = {}
            self.notice.set_text('Keyboard definitions are unavailable. Existing settings have been preserved.')
        self.layout.connect('notify::selected', self.select_layout)
        self.variant.connect('notify::selected', self.select_variant)
        self.handlers = [self.settings.connect('changed::sources', self.queue_render),
                         self.settings.connect('writable-changed::sources', self.queue_render)]
        self.render()

    def queue_render(self, *_):
        # GSettings can emit synchronously inside notify::selected. Replacing
        # a combo's model there invalidates GTK's in-flight selection objects.
        if not self.closed and not self.pending:
            self.pending = GLib.idle_add(self.flush_render)

    def flush_render(self):
        self.pending = 0
        self.render()
        return GLib.SOURCE_REMOVE

    def render(self, *_):
        if self.closed:
            return
        self.updating = True
        try:
            sources = self.settings.get_value('sources').unpack()
            current, variant = primary(sources)
            choices = sorted(self.definitions.items(), key=lambda item: item[1][0].casefold())
            self.layout_ids = [name for name, _ in choices]
            labels = [definition[0] for _, definition in choices]
            if current not in self.layout_ids:
                self.layout_ids.insert(0, current)
                labels.insert(0, 'Custom layout: '+current[:80])
            choices = tuple(zip(self.layout_ids, labels))
            if choices != self.layout_choices:
                self.layout_choices = choices
                self.layout.set_model(Gtk.StringList.new(labels))
            self.layout.set_selected(self.layout_ids.index(current))
            variants = list(self.definitions.get(current, ('', (('', 'Standard'),)))[1])
            self.variant_ids = [name for name, _ in variants]
            if variant not in self.variant_ids:
                self.variant_ids.insert(0, variant)
                variants.insert(0, (variant, 'Custom variant: '+variant[:80]))
            choices = tuple(variants)
            if choices != self.variant_choices:
                self.variant_choices = choices
                self.variant.set_model(Gtk.StringList.new([label for _, label in variants]))
            self.variant.set_selected(self.variant_ids.index(variant))
            writable = self.settings.is_writable('sources') and bool(self.definitions)
            self.layout.set_sensitive(writable)
            self.variant.set_sensitive(writable and current in self.definitions and len(variants)>1)
            if self.definitions:
                has_methods = any(kind != 'xkb' for kind, _ in sources)
                self.notice.set_text('Saved input methods remain available in the GNOME fallback. This preview configures physical keyboard layouts.' if has_methods else '')
                self.notice.set_visible(has_methods)
        finally:
            self.updating = False

    def select_layout(self, row, _property):
        if self.closed or self.updating or row.get_selected() >= len(self.layout_ids):
            return
        selected = self.layout_ids[row.get_selected()]
        if selected in self.definitions:
            self.write(selected, '')

    def select_variant(self, row, _property):
        if self.closed or self.updating or row.get_selected() >= len(self.variant_ids):
            return
        current, _ = primary(self.settings.get_value('sources').unpack())
        variant = self.variant_ids[row.get_selected()]
        if current in self.definitions and variant in dict(self.definitions[current][1]):
            self.write(current, variant)

    def write(self, layout, variant):
        if not self.settings.is_writable('sources'):
            self.queue_render()
            return
        sources = self.settings.get_value('sources').unpack()
        if not self.settings.set_value('sources', GLib.Variant('a(ss)', with_primary(sources, layout, variant))):
            self.queue_render()

    def cleanup(self):
        if self.closed:
            return
        self.closed = True
        if self.pending:
            GLib.source_remove(self.pending)
            self.pending = 0
        for handler in self.handlers:
            self.settings.disconnect(handler)
        self.handlers.clear()
