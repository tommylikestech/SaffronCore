#!/usr/bin/python3
"""SaffronCore's native GTK 4 welcome and hardware control center."""
import subprocess
import os
import sys
import threading
import logging
import importlib
from concurrent.futures import ThreadPoolExecutor
from collections import OrderedDict
from pathlib import Path

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import Adw, Gdk, GdkPixbuf, Gio, GLib, GObject, Gtk, Pango
from hardware import snapshot
from preferences import PAGES, matches
from device_settings import GROUPS, matching_entries, best_match
from interface import apply as apply_interface
from accounts import AccountDialog
from desktop_settings import pinned_settings, desktop_app

DATA = Path('/usr/share/saffroncore')
VERSION = (DATA / 'version').read_text().strip()
CHANNEL = (DATA / 'channel').read_text().strip()


def label(text, style=None, wrap=False, xalign=0):
    item = Gtk.Label(label=text, xalign=xalign, wrap=wrap)
    if style:
        item.add_css_class(style)
    if wrap:
        item.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
    return item


def box(vertical=True, spacing=12, style=None):
    item = Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL, spacing=spacing)
    if style:
        item.add_css_class(style)
    return item


def margins(widget, value):
    for side in ('top', 'bottom', 'start', 'end'):
        getattr(widget, 'set_margin_' + side)(value)


def settings(schema):
    source = Gio.SettingsSchemaSource.get_default()
    found = source.lookup(schema, True)
    if found is None and schema.startswith('org.gnome.shell.extensions.blur-my-shell'):
        directory = '/usr/share/gnome-shell/extensions/blur-my-shell@aunetx/schemas'
        try:
            source = Gio.SettingsSchemaSource.new_from_directory(directory, source, False)
            found = source.lookup(schema, True)
        except GLib.Error:
            pass
    return Gio.Settings.new_full(found, None, None) if found else None


class SaffronCore(Adw.Application):
    def __init__(self):
        super().__init__(application_id='org.saffroncore.Welcome', flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.add_main_option('page', 0, GLib.OptionFlags.NONE, GLib.OptionArg.STRING, 'Open a page', 'PAGE')
        self.add_main_option('device-panel', 0, GLib.OptionFlags.NONE, GLib.OptionArg.STRING, 'Open a device panel in Home', 'PANEL')
        self.add_main_option('first-run', 0, GLib.OptionFlags.NONE, GLib.OptionArg.NONE, 'Show once after first login', None)
        self.window = None
        self.requested_page = 'home'
        self._focus_timer = 0
        self._setting_connections = []
        self._preview_executor = None
        self._preview_jobs = {}
        self._preview_cache = OrderedDict()
        self._preview_closed = False
        self._nav_reveal = 0
        self._update_pages = None
        self._native_panels = {}
        self.connect('command-line', self.command_line)
        self.connect('activate', self.activate)
        self.connect('shutdown', self.cleanup)
        find = Gio.SimpleAction.new('find-settings', None)
        find.connect('activate', lambda *_: self.find_preferences())
        self.add_action(find)
        self.set_accels_for_action('app.find-settings', ['<Primary>f'])

    def command_line(self, _, command):
        options = command.get_options_dict()
        state = Path(GLib.get_user_state_dir()) / 'saffroncore' / 'welcomed'
        if options.contains('first-run') and state.exists():
            return 0
        page = options.lookup_value('page', None)
        panel = options.lookup_value('device-panel', None)
        target = tuple(panel.unpack().split('/')) if panel else None
        if target is not None and target not in {entry[3] for _group, entries in GROUPS for entry in entries}:
            command.printerr_literal('Unknown device panel\n')
            return 2
        self.requested_page = 'devices' if target else page.unpack() if page else 'home'
        self.activate()
        if target:
            self.device_panel(target)
        return 0

    def cleanup(self, *_):
        for panel in self._native_panels.values():
            panel.cleanup()
        self._preview_closed = True
        for future in self._preview_jobs.values():
            future.cancel()
        self._preview_jobs.clear()
        if self._preview_executor:
            self._preview_executor.shutdown(wait=False, cancel_futures=True)
        if self._nav_reveal:
            self.nav.remove_tick_callback(self._nav_reveal)
            self._nav_reveal = 0
        if self._focus_timer:
            GLib.Source.remove(self._focus_timer)
        if getattr(self, '_look_id', 0):
            self._interface.disconnect(self._look_id)
        for source, ident in self._setting_connections:
            source.disconnect(ident)
        self._setting_connections = []

    def activate(self, *_):
        if self.window:
            self.go(self.requested_page if self.requested_page in self.rows else 'home')
            self.window.present()
            return
        state = Path(GLib.get_user_state_dir()) / 'saffroncore' / 'welcomed'
        state.parent.mkdir(parents=True, exist_ok=True)
        state.touch()
        css = Gtk.CssProvider()
        css.load_from_path(str(DATA / 'welcome.css'))
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.window = Adw.ApplicationWindow(application=self, title='SaffronCore Home', default_width=1060, default_height=720)
        self.window.set_size_request(560, 420)
        self.window.connect('close-request', self.close_requested)
        apply_interface(self.window)
        self.window.add_css_class('saffroncore')
        self._interface = settings('org.gnome.desktop.interface')
        self.toast = Adw.ToastOverlay()
        self.window.set_content(self.toast)
        outer = box(spacing=0)
        self.toast.set_child(outer)
        header = Adw.HeaderBar()
        header.set_title_widget(label('SaffronCore Home', 'card-heading'))
        self.sidebar_button = Gtk.ToggleButton(icon_name='sidebar-show-symbolic', tooltip_text='Show navigation')
        header.pack_start(self.sidebar_button)
        compass = Gtk.Button(icon_name='saffroncore-compass', tooltip_text='Ask SaffronCore · Super + K')
        compass.connect('clicked', lambda *_: self.shell_action('OpenCompass'))
        header.pack_end(compass)
        if Path('/run/live/medium/live/filesystem.squashfs').exists():
            header.pack_end(self.button('Install SaffronCore', lambda: self.launch(['calamares-install-debian']), True))
        outer.append(header)
        body = Adw.OverlaySplitView()
        self.split = body
        body.set_min_sidebar_width(230)
        body.set_max_sidebar_width(230)
        body.set_pin_sidebar(True)
        body.set_vexpand(True)
        outer.append(body)
        self.sidebar_button.bind_property('active', body, 'show-sidebar', GObject.BindingFlags.BIDIRECTIONAL | GObject.BindingFlags.SYNC_CREATE)
        body.connect('notify::collapsed', lambda *_: self.sidebar_button.set_visible(body.get_collapsed()))
        self.sidebar_button.set_visible(False)
        body.set_show_sidebar(True)
        breakpoint = Adw.Breakpoint.new(Adw.BreakpointCondition.parse('max-width: 820sp'))
        breakpoint.add_setter(body, 'collapsed', True)
        self.window.add_breakpoint(breakpoint)
        sidebar = box(spacing=0, style='sidebar')
        body.set_sidebar(sidebar)
        brand = box(False, 10)
        margins(brand, 20)
        icon = Gtk.Image.new_from_icon_name('saffroncore')
        icon.set_pixel_size(30)
        brand.append(icon)
        brand.append(label('SaffronCore', 'brand'))
        sidebar.append(brand)
        self.find_settings = Gtk.SearchEntry(placeholder_text='Find a setting', search_delay=100)
        self.find_settings.set_tooltip_text('Search settings · Ctrl F')
        self.find_settings.set_margin_start(16)
        self.find_settings.set_margin_end(16)
        self.find_settings.set_margin_bottom(10)
        self.find_settings.connect('search-changed', lambda *_: self.filter_preferences())
        self.find_settings.connect('activate', lambda *_: self.open_first_match())
        self.find_settings.connect('stop-search', lambda *_: self.find_settings.set_text(''))
        sidebar.append(self.find_settings)
        self.nav = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        self.nav.connect('map', lambda *_: self.reveal_selection(self.nav.get_selected_row()))
        self.nav.set_header_func(self.navigation_header)
        nav_scroll = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.nav_scroll = nav_scroll
        nav_scroll.set_child(self.nav)
        sidebar.append(nav_scroll)
        self.no_matches = label('No matching settings', 'caption')
        margins(self.no_matches, 18)
        self.no_matches.set_visible(False)
        sidebar.append(self.no_matches)
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=180)
        self.stack.set_hexpand(True)
        body.set_content(self.stack)
        self.rows = {}
        self._pages = {}
        for key, name, glyph, group, _terms in PAGES:
            create = self.search_preferences if key == 'search' else getattr(self, key)
            row = Gtk.ListBoxRow()
            line = box(False, 12)
            line.append(Gtk.Image.new_from_icon_name(glyph))
            line.append(label(name))
            row.set_child(line)
            row.key = key
            row.group = group
            self.nav.append(row)
            self.rows[key] = row
            scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
            self._pages[key] = (scroll, create)
            self.stack.add_named(scroll, key)
        self.nav.connect('row-selected', self.select_page)
        self.nav.select_row(self.rows.get(self.requested_page, self.rows['home']))
        footer = box(spacing=5)
        margins(footer, 20)
        footer.append(label('SaffronCore ' + VERSION, 'footer'))
        footer.append(label('Desktop & device controls', 'caption'))
        sidebar.append(footer)
        self._look_id = self._interface.connect('changed::color-scheme', lambda *_: self.apply_app_look())
        self.apply_app_look()
        self.window.present()

    def navigation_header(self, row, before):
        row.set_header(label(row.group, 'nav-group') if before is None or before.group != row.group else None)

    def close_requested(self, *_):
        if self._update_pages and self._update_pages.busy:
            self.notify('An update task is still running. This window will stay open until it finishes.')
            return True
        return False

    def update_pages(self):
        if self._update_pages is None:
            sys.path.insert(0, '/usr/share/saffroncore-recovery-update')
            from update_app import UpdatePages
            self._update_pages = UpdatePages(self.window)
        return self._update_pages

    def updates(self):
        return self.update_pages().system

    def packages(self):
        return self.update_pages().packages

    def find_preferences(self):
        if self.split.get_collapsed():
            self.split.set_show_sidebar(True)
        self.find_settings.grab_focus()

    def filter_preferences(self):
        found = matches(self.find_settings.get_text())
        for key, row in self.rows.items():
            row.set_visible(key in found)
        self.nav.invalidate_headers()
        self.no_matches.set_visible(not found)

    def open_first_match(self):
        query = self.find_settings.get_text()
        found = matches(query)
        if found:
            self.nav.select_row(self.rows[found[0]])
            if found[0] == 'devices' and query.strip() and matching_entries(query):
                self.device_search.set_text(query)
                self.filter_device_settings()

    def go(self, key):
        self.find_settings.set_text('')
        self.filter_preferences()
        self.nav.select_row(self.rows[key])

    def select_page(self, _, row):
        if row is None:
            return
        scroll, create = self._pages[row.key]
        if scroll.get_child() is None:
            content = create()
            margins(content, 28)
            clamp = Adw.Clamp(maximum_size=900, tightening_threshold=700, child=content)
            scroll.set_child(clamp)
        self.stack.set_visible_child_name(row.key)
        if self.split.get_collapsed():
            self.split.set_show_sidebar(False)
        if self._focus_timer:
            GLib.Source.remove(self._focus_timer)
            self._focus_timer = 0
        if row.key == 'home':
            self.update_focus()
        self.reveal_selection(row)

    def reveal_selection(self, row):
        if self._nav_reveal:
            self.nav.remove_tick_callback(self._nav_reveal)
            self._nav_reveal = 0
        if row is None or not self.nav.get_mapped():
            return
        attempts = 0
        def reveal(_widget, _clock):
            nonlocal attempts
            attempts += 1
            if self.nav.get_selected_row() is not row or not self.nav.get_mapped():
                self._nav_reveal = 0
                return False
            allocated, bounds = row.compute_bounds(self.nav_scroll)
            if not allocated or not bounds.get_height():
                if attempts < 8:
                    return True
                self._nav_reveal = 0
                return False
            adjustment = self.nav_scroll.get_vadjustment()
            # Bounds include the row's CSS padding, unlike get_height().
            top = bounds.get_y()
            bottom = top + bounds.get_height()
            visible_height = self.nav_scroll.get_height()
            if top < 0:
                adjustment.set_value(adjustment.get_value() + top)
            elif bottom > visible_height:
                adjustment.set_value(adjustment.get_value() + bottom - visible_height)
            self._nav_reveal = 0
            return False
        self._nav_reveal = self.nav.add_tick_callback(reveal)

    def apply_app_look(self):
        light = self._interface.get_string('color-scheme') != 'prefer-dark'
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_LIGHT if light else Adw.ColorScheme.FORCE_DARK)
        if light:
            self.window.remove_css_class('night')
        else:
            self.window.add_css_class('night')

    def shell_action(self, method):
        native = os.environ.get('XDG_SESSION_DESKTOP') == 'saffroncore-native'
        def finished(connection, result):
            try:
                connection.call_finish(result)
            except GLib.Error:
                self.notify('The SaffronCore desktop is locked or unavailable.' if native else
                    'Enable SaffronCore Desktop in Extensions to use Ask SaffronCore and Focus.')
        self.get_dbus_connection().call('org.saffroncore.Shell' if native else 'org.gnome.Shell', '/org/saffroncore/Shell', 'org.saffroncore.Shell', method,
            None, None, Gio.DBusCallFlags.NONE, 3000, None, finished)

    def notify(self, text):
        self.toast.add_toast(Adw.Toast.new(text))

    def launch(self, argv):
        try:
            subprocess.Popen(argv, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError as error:
            self.notify(f'Could not open application: {error.strerror}')

    def button(self, text, callback, primary=False):
        item = Gtk.Button(label=text)
        item.add_css_class('suggested-action' if primary else 'soft')
        item.connect('clicked', lambda *_: callback())
        return item

    def heading(self, title, subtitle):
        page = box(spacing=22)
        head = box(spacing=8)
        head.append(label(title, 'page-title'))
        head.append(label(subtitle, 'subtitle', True))
        page.append(head)
        return page

    def card(self, title, text, glyph, action, callback):
        card = box(spacing=12, style='card')
        card.set_hexpand(True)
        icon = Gtk.Image.new_from_icon_name(glyph)
        icon.set_halign(Gtk.Align.START)
        icon.set_pixel_size(26)
        card.append(icon)
        card.append(label(title, 'card-heading'))
        desc = label(text, 'subtitle', True)
        desc.set_vexpand(True)
        desc.set_valign(Gtk.Align.START)
        card.append(desc)
        card.append(self.button(action, callback))
        return card

    def home(self):
        page = self.heading('Overview', 'Desktop, device and everyday controls.')
        hero = box(False, 20, 'workspace-card')
        words = box(spacing=8)
        words.set_hexpand(True)
        words.set_valign(Gtk.Align.CENTER)
        words.append(label('SAFFRONCORE ' + VERSION, 'eyebrow'))
        words.append(label('Your desktop', 'workspace-title', True))
        words.append(label('Wallpaper, colors and layout.', 'subtitle', True))
        customize = self.button('Personalize', lambda: self.go('appearance'), True)
        customize.set_halign(Gtk.Align.START)
        words.append(customize)
        hero.append(words)
        hero.append(self.desktop_preview())
        page.append(hero)
        for entries in [
            [('Taskbar & apps','Your pinned apps, in your order','view-grid-symbolic','taskbar'),
             ('Device settings','All hardware, accounts and system controls','preferences-system-symbolic','devices')],
            [('Productivity Bar','Media, notifications and Focus','audio-x-generic-symbolic','productivity'),
             ('Widgets','Keep useful things in view','preferences-desktop-display-symbolic','widgets')],
        ]:
            row = Gtk.Box(spacing=12, homogeneous=True)
            for title, description, icon, key in entries:
                row.append(self.navigation_card(title, description, icon, lambda k=key: self.go(k)))
            page.append(row)
        self._focus_settings = settings('org.gnome.shell.extensions.saffroncore')
        focus = box(False, 14, 'card')
        focus.append(Gtk.Image.new_from_icon_name('saffroncore-focus-symbolic'))
        focus.append(label('Focus', 'card-heading'))
        self.focus_counter = label('', 'metric');self.focus_counter.set_hexpand(True)
        focus.append(self.focus_counter)
        self.focus_button = self.button('Start focus', lambda: self.shell_action('ToggleFocus'))
        focus.append(self.focus_button);page.append(focus)
        for key in ('focus-until', 'focus-duration'):
            ident = self._focus_settings.connect('changed::' + key, lambda *_: self.update_focus())
            self._setting_connections.append((self._focus_settings, ident))
        row = Gtk.Box(spacing=12, homogeneous=True)
        row.append(self.navigation_card('SaffronCore updates', 'New features for your desktop', 'saffroncore-release-update', lambda: self.go('updates')))
        row.append(self.navigation_card('Apps & system', 'Security fixes and essential updates', 'saffroncore-package-updates', lambda: self.go('packages')))
        page.append(row)
        return page

    def navigation_card(self, title, subtitle, icon, callback):
        button = Gtk.Button()
        button.add_css_class('navigation-card')
        row = box(False, 14)
        image = Gtk.Image.new_from_icon_name(icon)
        image.set_pixel_size(22)
        image.add_css_class('navigation-icon')
        row.append(image)
        words = box(spacing=5)
        words.set_hexpand(True)
        words.append(label(title, 'card-heading', True))
        words.append(label(subtitle, 'subtitle', True))
        row.append(words)
        row.append(Gtk.Image.new_from_icon_name('go-next-symbolic'))
        button.set_child(row)
        button.connect('clicked', lambda *_: callback())
        return button

    def desktop_preview(self):
        preview = Gtk.Overlay()
        preview.add_css_class('desktop-preview')
        preview.set_overflow(Gtk.Overflow.HIDDEN)
        preview.set_size_request(210, 146)
        preview.set_valign(Gtk.Align.CENTER)
        picture = Gtk.Picture(content_fit=Gtk.ContentFit.COVER, can_shrink=True)
        preview.set_child(picture)
        background = settings('org.gnome.desktop.background')
        last_uri = None
        def sync_wallpaper(*_):
            nonlocal last_uri
            key = 'picture-uri-dark' if self._interface.get_string('color-scheme') == 'prefer-dark' else 'picture-uri'
            uri = background.get_string(key)
            if uri == last_uri: return
            last_uri = uri
            file = Gio.File.new_for_uri(uri) if uri.startswith('file:') else None
            self.load_preview(picture, file.get_path() if file else None)
        for source, key in [(background, 'picture-uri'), (background, 'picture-uri-dark'), (self._interface, 'color-scheme')]:
            self._setting_connections.append((source, source.connect('changed::' + key, sync_wallpaper)))
        sync_wallpaper()
        shelf = box(False, 8, 'preview-shelf')
        shelf.set_halign(Gtk.Align.CENTER)
        shelf.set_valign(Gtk.Align.END)
        shelf.set_margin_bottom(10)
        pinned = pinned_settings()
        def sync_pins(*_):
            while child := shelf.get_first_child(): shelf.remove(child)
            for ident in pinned.get_strv('favorite-apps')[:5]:
                app = desktop_app(ident)
                if app and app.get_icon():
                    icon = Gtk.Image.new_from_gicon(app.get_icon())
                    icon.set_pixel_size(20)
                    shelf.append(icon)
        self._setting_connections.append((pinned, pinned.connect('changed::favorite-apps', sync_pins)))
        sync_pins()
        preview.add_overlay(shelf)
        return preview

    def load_preview(self, picture, filename):
        """Decode small previews off the UI thread; never retain desktop-size textures."""
        generation = getattr(picture, '_preview_generation', 0) + 1
        picture._preview_generation = generation
        previous = self._preview_jobs.pop(picture, None)
        if previous:
            previous.cancel()
        if not filename or self._preview_closed:
            picture.set_paintable(None)
            return
        if self._preview_executor is None:
            self._preview_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='saffron-thumbnail')
        def load():
            try:
                path = Path(filename)
                stat = path.stat()
                if not path.is_file() or stat.st_size > 64 * 1024 * 1024:
                    raise ValueError('Preview unavailable')
                key = (str(path), stat.st_mtime_ns, stat.st_size)
                pixbuf = self._preview_cache.get(key)
                if pixbuf is None:
                    _format, width, height = GdkPixbuf.Pixbuf.get_file_info(str(path))
                    if width <= 0 or height <= 0 or width * height > 64_000_000:
                        raise ValueError('Preview dimensions exceed the limit')
                    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), 420, 292, True)
                    self._preview_cache[key] = pixbuf
                    while len(self._preview_cache) > 8:
                        self._preview_cache.popitem(last=False)
                self._preview_cache.move_to_end(key)
            except (GLib.Error, OSError, TypeError, ValueError):
                pixbuf = None
            def show():
                if not self._preview_closed and generation == picture._preview_generation:
                    self._preview_jobs.pop(picture, None)
                    picture.set_paintable(Gdk.Texture.new_for_pixbuf(pixbuf) if pixbuf else None)
                return False
            GLib.idle_add(show)
        self._preview_jobs[picture] = self._preview_executor.submit(load)


    def update_focus(self):
        if self._focus_timer:
            GLib.Source.remove(self._focus_timer)
            self._focus_timer = 0
        until = self._focus_settings.get_int64('focus-until') if self._focus_settings else 0
        seconds = max(0, until - GLib.get_real_time() // 1000000)
        duration = self._focus_settings.get_int('focus-duration')
        self.focus_counter.set_text(f'{seconds // 60:02d}:{seconds % 60:02d}' if seconds else f'{duration}:00')
        self.focus_button.set_label('End focus' if seconds else 'Start focus')
        if seconds and self.stack.get_visible_child_name() == 'home':
            self._focus_timer = GLib.timeout_add_seconds(1, self.update_focus)
        return False

    def switch_row(self, title, subtitle, active, callback):
        row = box(False, 20)
        words = box(spacing=5)
        words.set_hexpand(True)
        words.append(label(title, 'card-heading'))
        words.append(label(subtitle, 'subtitle', True))
        row.append(words)
        toggle = Gtk.Switch(active=active, valign=Gtk.Align.CENTER)
        toggle.update_property([Gtk.AccessibleProperty.LABEL], [title])
        toggle.connect('notify::active', lambda widget, _: callback(widget.get_active()))
        row.append(toggle)
        row.toggle = toggle
        return row

    def set_glass(self, enabled):
        for part in ('panel', 'dash-to-dock', 'overview', 'appfolder'):
            setting = settings('org.gnome.shell.extensions.blur-my-shell.' + part)
            if setting:
                setting.set_boolean('blur', enabled)
        self.notify('Glass effects enabled' if enabled else 'Glass effects reduced')

    def appearance(self):
        native = os.environ.get('XDG_SESSION_DESKTOP') == 'saffroncore-native'
        page = self.heading('Appearance', 'Choose a wallpaper, color scheme and desktop effects.')
        modes = Gtk.Box(spacing=14, homogeneous=True)
        for name, file, scheme in [('Orbit', 'orbit.svg', 'default'), ('Paper', 'paper.svg', 'default'), ('Night', 'night.svg', 'prefer-dark')]:
            card = box(spacing=12, style='card')
            preview = Gtk.Picture(content_fit=Gtk.ContentFit.COVER, can_shrink=True)
            self.load_preview(preview, '/usr/share/backgrounds/saffroncore/' + file)
            preview.set_size_request(-1, 100)
            preview.set_can_shrink(True)
            card.append(preview)
            card.append(self.button(name, lambda f=file, s=scheme: self.set_look(f, s)))
            modes.append(card)
        page.append(modes)
        layouts = box(False, 12)
        if not native:
            layouts.append(self.button('Restore default appearance', lambda: self.launch(['/usr/bin/python3', '/usr/share/saffroncore/session.py', '--apply'])))
        layouts.append(self.button('Open app library', lambda: self.shell_action('OpenLibrary')))
        page.append(layouts)
        glass = settings('org.gnome.shell.extensions.blur-my-shell.panel')
        interface = settings('org.gnome.desktop.interface')
        toggles = box(spacing=20, style='card')
        if not native:
            toggles.append(self.switch_row('Frosted glass', 'Blur the panel, dock and overview. Turn off to reduce GPU work.', glass.get_boolean('blur') if glass else False, self.set_glass))
            toggles.append(Gtk.Separator())
        toggles.append(self.switch_row('Animations', 'Transitions when opening apps and moving between workspaces.', interface.get_boolean('enable-animations'), lambda enabled: interface.set_boolean('enable-animations', enabled)))
        page.append(toggles)
        typography = box(spacing=18, style='card')
        typography.append(label('Typography', 'section-title'))
        typography.append(label('Clear, comfortable text across your desktop. Apps with their own font settings may use those instead.', 'subtitle', True))
        for key, title in [('font-name', 'Interface'), ('document-font-name', 'Reading'), ('monospace-font-name', 'Code and terminal')]:
            typography.append(self.font_preference(interface, key, title))
        typography.append(self.button('Restore SaffronCore fonts', lambda: self.restore_fonts(interface)))
        page.append(typography)
        pointer = box(spacing=18, style='card')
        pointer.append(label('Pointer', 'section-title'))
        themes = [('SaffronCore-Cursor', 'SaffronCore'), ('Adwaita', 'Adwaita')]
        current = interface.get_string('cursor-theme')
        if current not in dict(themes): themes.append((current, current))
        pointer.append(self.preference_choice(interface, 'cursor-theme', 'Cursor theme', 'A warm outline with clear pointer, typing, resize and busy states.', themes))
        pointer.append(self.preference_choice(interface, 'cursor-size', 'Cursor size', 'Choose a comfortable size for your display.', [(n, str(n) + ' px') for n in (24,32,48,64)]))
        page.append(pointer)
        detail = box(spacing=18, style='card')
        detail.append(self.preference_choice(interface, 'accent-color', 'Accent color', 'Used by supported apps and SaffronCore controls.', [(v, v.title()) for v in ['blue','teal','green','yellow','orange','red','pink','purple','slate']]))
        detail.append(self.preference_choice(interface, 'clock-format', 'Clock format', 'Taskbar and desktop clocks.', [('24h','24-hour'),('12h','12-hour')]))
        detail.append(self.preference_switch(interface, 'clock-show-date', 'Date in taskbar', 'Display the date next to the time.'))
        detail.append(self.preference_switch(interface, 'clock-show-weekday', 'Weekday in taskbar', 'Display the day of the week.'))
        detail.append(self.preference_switch(settings('org.gnome.desktop.calendar'), 'show-weekdate', 'Calendar week numbers', 'Show week numbers in the taskbar calendar.'))
        if not native:
            detail.append(self.preference_switch(settings('org.gnome.shell.extensions.saffroncore'), 'menu-effects', 'SaffronCore menu surfaces', 'Glass styling for quick settings and the calendar.'))
        page.append(detail)
        if native:
            page.append(label('Native desktop preview: glass effects are still in development. Your GNOME appearance settings are kept for the fallback session.', 'caption', True))
        else:
            actions = box(False, 12)
            actions.append(self.button('More desktop settings', lambda: self.launch(['gnome-control-center', 'background'])))
            actions.append(self.button('Manage extensions', lambda: self.launch(['gnome-extensions-app'])))
            page.append(actions)
            page.append(label('Glass applies to the GNOME shell. App windows keep their native, readable surfaces.', 'caption', True))
        return page

    def font_preference(self, source, key, title):
        row = box(False, 18)
        name = label(title, 'card-heading')
        name.set_hexpand(True)
        row.append(name)
        chooser = Gtk.FontDialogButton(dialog=Gtk.FontDialog(title=title + ' font'))
        chooser.set_valign(Gtk.Align.CENTER)
        chooser.set_font_desc(Pango.FontDescription.from_string(source.get_string(key)))
        chooser.set_use_font(False)
        chooser.set_use_size(False)
        def changed(widget, _):
            value = widget.get_font_desc().to_string()
            if value != source.get_string(key):
                source.set_string(key, value)
        chooser.connect('notify::font-desc', changed)
        ident = source.connect('changed::' + key, lambda *_: chooser.set_font_desc(Pango.FontDescription.from_string(source.get_string(key))))
        self._setting_connections.append((source, ident))
        row.append(chooser)
        return row

    def restore_fonts(self, interface):
        for key, value in [('font-name', 'Inter 11'), ('document-font-name', 'Inter 11'), ('monospace-font-name', 'Monospace 10')]:
            interface.set_string(key, value)
        settings('org.gnome.desktop.wm.preferences').set_string('titlebar-font', 'Inter Semi-Bold 11')
        self.notify('SaffronCore fonts restored')

    def preference_switch(self, source, key, title, subtitle):
        # A settings-driven reset must not be written back as an explicit default.
        row = self.switch_row(title, subtitle, source.get_boolean(key),
            lambda value: source.set_boolean(key, value) if source.get_boolean(key) != value else None)
        source.bind(key, row.toggle, 'active', Gio.SettingsBindFlags.DEFAULT)
        return row

    def preference_choice(self, source, key, title, subtitle, choices):
        row = box(False, 18)
        words = box(spacing=5)
        words.set_hexpand(True)
        words.append(label(title, 'card-heading'))
        words.append(label(subtitle, 'subtitle', True))
        row.append(words)
        values = [value for value, _ in choices]
        dropdown = Gtk.DropDown.new_from_strings([name for _, name in choices])
        dropdown.set_valign(Gtk.Align.CENTER)
        def selection():
            value = source.get_value(key).unpack()
            return values.index(value) if value in values else Gtk.INVALID_LIST_POSITION
        dropdown.set_selected(selection())
        def write(widget, _):
            selected = widget.get_selected()
            if selected >= len(values):
                return
            value = values[selected]
            current = source.get_value(key)
            if current.unpack() != value:
                source.set_value(key, GLib.Variant(current.get_type_string(), value))
        dropdown.connect('notify::selected', write)
        ident = source.connect('changed::' + key, lambda *_: dropdown.set_selected(selection()))
        self._setting_connections.append((source, ident))
        row.append(dropdown)
        return row

    def native_panel(self, target):
        panels = {('sound',):('sound_settings', 'SoundDialog'), ('power',):('power_settings', 'PowerDialog'),
                  ('network',):('network_settings', 'NetworkDialog'),
                  ('wifi',):('wifi_settings', 'WifiDialog'),
                  ('keyboard',):('keyboard_settings', 'KeyboardDialog'),
                  ('mouse',):('pointer_settings', 'PointerDialog'),
                  ('bluetooth',):('bluetooth_settings', 'BluetoothDialog'),
                  ('system','datetime'):('clock_settings', 'ClockDialog'),
                  ('system','users'):('users_settings', 'UsersDialog'),
                  ('display',):('display_settings', 'DisplayDialog')}
        panel = panels.get(target)
        if os.environ.get('XDG_SESSION_DESKTOP') == 'saffroncore-native' and panel and (DATA/('native/'+panel[0]+'.py')).is_file():
            return panel
        return None

    def device_panel(self, target):
        native = os.environ.get('XDG_SESSION_DESKTOP') == 'saffroncore-native'
        native_pages = {('notifications',):'session', ('privacy',):'security',
                        ('background',):'appearance', ('system',):'hardware',
                        ('search',):'search', ('multitasking',):'shortcuts'}
        if native and target in native_pages:
            self.go(native_pages[target])
            return
        panel = self.native_panel(target)
        if panel:
            try:
                native_path = str(DATA/'native')
                if native_path not in sys.path:
                    sys.path.insert(0, native_path)
                current = self._native_panels.get(target)
                if current is None or current.closed:
                    factory = getattr(importlib.import_module(panel[0]), panel[1])
                    if target == ('power',):
                        current = factory(lambda: self.go('session'))
                    elif target in (('network',), ('wifi',)):
                        current = factory(lambda: self.launch(['nm-connection-editor']))
                    else:
                        current = factory()
                    self._native_panels[target] = current
                current.present(self.window)
            except Exception:
                logging.exception('Native device settings could not be opened')
                self.notify('Device settings could not be opened. Try closing and reopening Home.')
            return
        if native:
            title = next((name for _group, entries in GROUPS for name, _description, _icon, args in entries if args == target), 'These settings')
            dialog = Adw.AlertDialog(heading='Not available in this session',
                body=title + ' controls are not supported by this native desktop build yet. Your current settings have not changed.')
            dialog.add_response('close', 'Close')
            dialog.set_close_response('close')
            dialog.present(self.window)
            return
        self.launch(['gnome-control-center', *target])

    def devices(self):
        page = self.heading('Device settings', 'Configure your hardware, accounts and system controls.')
        if os.environ.get('XDG_SESSION_DESKTOP') != 'saffroncore-native':
            page.append(self.button('Open all device settings', lambda: self.launch(['gnome-control-center']), True))
        self.device_search = Gtk.SearchEntry(placeholder_text='Find users, printers, Wi-Fi, privacy…', search_delay=100)
        page.append(self.device_search)
        self.device_groups = []
        self.device_rows = {}
        for title, entries in GROUPS:
            group = Adw.PreferencesGroup(title=GLib.markup_escape_text(title))
            group.add_css_class('device-settings-group')
            page.append(group)
            group_rows = []
            for name, description, icon, args in entries:
                if args == ('power',) and self.native_panel(args):
                    description = 'Battery status, power mode, battery percentage and screen locking'
                if args == ('network',) and self.native_panel(args):
                    description = 'Ethernet status and saved connections; advanced connection and VPN editor'
                if args == ('keyboard',) and self.native_panel(args):
                    description = 'Keyboard layout, variants, repeat keys and a typing test'
                if args == ('display',) and self.native_panel(args):
                    description = 'Resolution, scaling, orientation and monitor arrangement'
                if args == ('wifi',) and self.native_panel(args):
                    description = 'Nearby wireless networks, saved connections and connection status'
                if args == ('mouse',) and self.native_panel(args):
                    description = 'Mouse and touchpad speed, buttons, scrolling, tapping and a button test'
                if args == ('bluetooth',) and self.native_panel(args):
                    description = 'Bluetooth adapters, pairing, saved devices and connection permissions'
                if args == ('system','datetime') and self.native_panel(args):
                    description = 'Date, time zone, automatic time and clock appearance'
                if args == ('system','users') and os.environ.get('XDG_SESSION_DESKTOP') == 'saffroncore-native':
                    description = 'Passwords, account names, administrator access and account removal with files preserved'
                row = Adw.ActionRow(title=name, subtitle=description, activatable=True, use_markup=False)
                row.set_title_lines(2)
                row.set_subtitle_lines(3)
                row.add_prefix(Gtk.Image.new_from_icon_name(icon))
                internal = self.native_panel(args) is not None or (args == ('system', 'users') and os.environ.get('XDG_SESSION_DESKTOP') == 'saffroncore-native')
                row.add_suffix(Gtk.Image.new_from_icon_name('go-next-symbolic' if internal else 'adw-external-link-symbolic'))
                row.connect('activated', lambda _row, target=args: self.device_panel(target))
                group.add(row)
                self.device_rows[args] = row
                group_rows.append(row)
            self.device_groups.append((group, group_rows))
        self.device_no_matches = label('No matching device settings. Try another word.', 'subtitle', True)
        self.device_no_matches.set_visible(False)
        page.append(self.device_no_matches)
        self.device_search.connect('search-changed', lambda *_: self.filter_device_settings())
        self.device_search.connect('stop-search', lambda *_: self.device_search.set_text(''))
        self.device_search.connect('activate', lambda *_: self.open_first_device_setting())
        page.append(label(('Wi-Fi, Bluetooth, displays, Ethernet, sound, power, accounts, date, time, mouse, touchpad and typing controls open here in Home. Additional device integrations are still in development. '
                           if self.native_panel(('sound',)) else 'Full device controls open in the system Settings window. ')
                          + 'Some options need supported hardware or administrator authentication.', 'caption', True))
        color = settings('org.gnome.settings-daemon.plugins.color')
        display = box(spacing=18, style='card')
        display.append(label('Screen comfort', 'section-title'))
        if os.environ.get('XDG_SESSION_DESKTOP') == 'saffroncore-native':
            display.append(label('Night Light is not available in this native desktop preview yet.', 'subtitle', True))
        else:
            display.append(self.preference_switch(color, 'night-light-enabled', 'Night Light', 'Use a warmer display in the evening.'))
            display.append(self.preference_switch(color, 'night-light-schedule-automatic', 'Sunset to sunrise', 'Let the system choose the Night Light schedule.'))
        page.append(display)
        touchpad = settings('org.gnome.desktop.peripherals.touchpad')
        inputs = box(spacing=18, style='card')
        inputs.append(label('Touchpad', 'section-title'))
        inputs.append(self.preference_switch(touchpad, 'tap-to-click', 'Tap to click', 'A light tap works like a mouse click.'))
        inputs.append(self.preference_switch(touchpad, 'natural-scroll', 'Natural scrolling', 'Move content in the direction of your fingers.'))
        inputs.append(self.preference_switch(touchpad, 'disable-while-typing', 'Pause while typing', 'Reduce accidental touches when using the keyboard.'))
        page.append(inputs)
        return page

    def filter_device_settings(self):
        found = matching_entries(self.device_search.get_text())
        for args, row in self.device_rows.items():
            row.set_visible(args in found)
        for group, rows in self.device_groups:
            group.set_visible(any(row.get_visible() for row in rows))
        self.device_no_matches.set_visible(not found)

    def open_first_device_setting(self):
        # Enter can arrive before SearchEntry's debounce has filtered the rows.
        self.filter_device_settings()
        target = best_match(self.device_search.get_text())
        if target in self.device_rows:
            self.device_rows[target].emit('activated')

    def session(self):
        page = self.heading('Notifications & lock', 'Decide when to hear from apps and what stays private.')
        native = os.environ.get('XDG_SESSION_DESKTOP') == 'saffroncore-native'
        accounts = box(spacing=14, style='card')
        accounts.append(label('Accounts & sign-in', 'section-title'))
        accounts.append(label('Passwords are required and can be as short as four characters. Standard accounts need administrator approval for system changes.', 'subtitle', True))
        accounts.append(self.button('Change my password', lambda: AccountDialog(self.window, 'password').present()))
        accounts.append(self.button('Add standard account', lambda: AccountDialog(self.window, 'standard').present()))
        if native:
            accounts.append(self.button('Manage users', lambda: self.device_panel(('system', 'users'))))
        page.append(accounts)
        source = settings('org.gnome.desktop.notifications')
        group = box(spacing=18, style='card')
        group.append(self.preference_switch(source, 'show-banners', 'Notification banners', 'Show incoming notifications. Focus can pause these temporarily.'))
        if native:
            group.append(label('Notifications stay hidden while the native desktop is locked.', 'subtitle', True))
        else:
            group.append(Gtk.Separator())
            group.append(self.preference_switch(source, 'show-in-lock-screen', 'Notifications on the lock screen', 'Allow notifications while this device is locked. Individual app privacy settings still apply.'))
            group.append(Gtk.Separator())
            group.append(self.preference_switch(settings('org.gnome.desktop.sound'), 'event-sounds', 'System sounds', 'Play feedback for system events.'))
        page.append(group)
        lock = box(spacing=18, style='card')
        lock.append(label('Screen & locking', 'section-title'))
        lock.append(self.preference_choice(settings('org.gnome.desktop.session'), 'idle-delay', 'Inactivity timeout' if native else 'Blank screen',
            'Time before automatic locking; an existing lock delay also applies.' if native else 'Turn the display off after inactivity.',
            [(0,'Never'), (60,'1 minute'), (300,'5 minutes'), (600,'10 minutes'), (900,'15 minutes'), (1800,'30 minutes')]))
        lock.append(self.preference_switch(settings('org.gnome.desktop.screensaver'), 'lock-enabled', 'Automatic screen lock',
            'Lock after inactivity. Locking before sleep stays enabled.' if native else 'Require your password after the screen locks.'))
        lock.append(self.preference_switch(self._interface, 'show-battery-percentage', 'Battery percentage', 'Show the remaining charge in the taskbar when a battery is present.'))
        page.append(lock)
        source = settings('org.gnome.shell.extensions.saffroncore')
        style = box(spacing=18, style='card')
        style.append(label('Your lock screen', 'section-title'))
        style.append(label('Applies to your personal lock screen and its password prompt. The initial sign-in screen keeps system defaults.', 'subtitle', True))
        style.append(self.preference_choice(source, 'lock-clock-style', 'Clock style', 'A frosted surface or clean typography.', [('glass', 'Frosted glass'), ('minimal', 'Minimal')]))
        style.append(self.preference_choice(source, 'lock-clock-size', 'Clock size', 'Choose the size of the lock-screen clock.', [(40, 'Compact'), (52, 'Balanced'), (64, 'Large')]))
        style.append(self.preference_choice(source, 'lock-glass-opacity', 'Glass opacity', 'Adjust the tint behind the frosted clock.', [(n, str(n) + '%') for n in (0, 7, 14, 25, 40, 60)]))
        style.append(self.preference_switch(source, 'lock-show-date', 'Show date', 'Display the date below the clock.'))
        style.append(self.preference_switch(source, 'lock-show-greeting', 'Personal greeting', 'Show Hello and your account name above the password field.'))
        if native:
            chosen = label('', 'subtitle', True)
            def show_wallpaper(*_):
                filename = source.get_string('lock-wallpaper')
                chosen.set_label('Wallpaper: ' + (Path(filename).name if filename else 'SaffronCore Orbit'))
            show_wallpaper()
            self._setting_connections.append((source, source.connect('changed::lock-wallpaper', show_wallpaper)))
            style.append(chosen)
            style.append(self.button('Choose lock wallpaper', lambda: self.choose_lock_wallpaper(source)))
            style.append(self.button('Use SaffronCore Orbit', lambda: source.reset('lock-wallpaper')))
        style.append(self.button('Preview by locking', lambda: self.launch(
            ['saffroncore-native-lock'] if native else ['loginctl', 'lock-session'])))
        page.append(style)
        if native:
            page.append(label('Per-app notification controls are still in development. Lock-screen changes apply the next time you lock.', 'subtitle', True))
        else:
            page.append(self.navigation_card('Per-app notifications', 'Choose which apps can send notifications', 'preferences-system-notifications-symbolic', lambda: self.launch(['gnome-control-center', 'notifications'])))
        return page

    def choose_lock_wallpaper(self, source):
        chooser = Gtk.FileDialog(title='Choose lock-screen wallpaper')
        images = Gtk.FileFilter(name='PNG and JPEG images')
        images.add_mime_type('image/png')
        images.add_mime_type('image/jpeg')
        filters = Gio.ListStore.new(Gtk.FileFilter)
        filters.append(images)
        chooser.set_filters(filters)
        chooser.set_default_filter(images)
        def selected(dialog, result):
            try:
                filename = dialog.open_finish(result).get_path()
            except GLib.Error:
                return  # Cancellation leaves the existing preference untouched.
            if not filename or len(os.fsencode(filename)) > 4096:
                self.notify('Choose a local PNG or JPEG image.')
                return
            # Only bounded metadata/header checks run here. The locker validates
            # again when it opens the file; it never follows a symlink or FIFO.
            import stat
            try:
                fd = os.open(filename, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
                try:
                    info = os.fstat(fd)
                    if not stat.S_ISREG(info.st_mode) or not 8 <= info.st_size <= 16*1024*1024:
                        raise ValueError('Unsupported file')
                    header = os.read(fd, 8)
                finally:
                    os.close(fd)
                if not (header.startswith(b'\x89PNG\r\n\x1a\n') or header.startswith(b'\xff\xd8')):
                    raise ValueError('Unsupported image')
            except (OSError, ValueError):
                self.notify('Choose a regular PNG or JPEG file up to 16 MB.')
                return
            source.set_string('lock-wallpaper', filename)
            self.notify('Wallpaper saved for your next lock screen.')
        chooser.open(self.window, None, selected)

    def widgets(self):
        page = self.heading('Desktop widgets', 'Choose what appears behind your windows. Remove any widget with its × button, or restore it here.')
        source = settings('org.gnome.shell.extensions.saffroncore')
        group = box(spacing=18, style='card')
        for key, title, subtitle in [
            ('show-desktop-cards', 'Show desktop widgets', 'Turn all widgets on or off without changing your selection.'),
            ('show-clock-widget', 'Clock', 'Local time and day of the week.'),
            ('show-calendar-widget', 'Calendar', 'Date and a shortcut to Calendar.'),
            ('show-focus-widget', 'Focus', 'Start or stop your notification timer.'),
        ]:
            if key != 'show-desktop-cards':
                group.append(Gtk.Separator())
            group.append(self.preference_switch(source, key, title, subtitle))
        page.append(group)
        page.append(self.preference_choice(source, 'widget-position', 'Position', 'Place desktop widgets on either side.', [('left','Left'),('right','Right')]))
        page.append(label('Widgets are hidden in multitasking and on displays smaller than 960 × 650 logical pixels.', 'caption', True))
        return page

    def productivity(self):
        page = self.heading('Productivity Bar', 'Compact media controls, Focus and app activity at the top of the screen.')
        source = settings('org.gnome.shell.extensions.saffroncore')
        group = box(spacing=18, style='card')
        group.append(self.preference_switch(source, 'show-productivity-bar', 'Show Productivity Bar', 'Turn the bar on or off.'))
        group.append(Gtk.Separator())
        group.append(self.preference_switch(source, 'productivity-auto-hide', 'Hide while using apps', 'Show a small orb on the desktop; hide it over apps. Turn off to keep the orb visible over apps too.'))
        group.append(Gtk.Separator())
        group.append(self.preference_switch(source, 'productivity-notifications', 'Notifications from the bar', 'Banners expand from the bar and retreat when dismissed. Focus and notification settings still apply.'))
        group.append(Gtk.Separator())
        group.append(self.preference_choice(source, 'productivity-position', 'Position', 'Choose where it appears along the top edge.', [('left', 'Left'), ('center', 'Center'), ('right', 'Right')]))
        page.append(group)
        page.append(label('Press Super + B to reveal the bar with the keyboard. Tab moves between its controls; Escape returns it to the orb. Hover over the orb to expand it; move away to collapse. The bar stays out of fullscreen apps and multitasking.', 'subtitle', True))
        page.append(self.preference_choice(source, 'productivity-opacity', 'Surface opacity', 'Lower values make the orb and bar more transparent. Text stays readable. Use screen blanking for an idle OLED display.', [(n, str(n) + '%') for n in range(0, 101, 10)]))
        page.append(self.preference_switch(source, 'productivity-artwork', 'Media cover artwork', 'Show the cover supplied by your player. Online covers contact that artwork server when the bar opens. Turn off to avoid these requests.'))
        page.append(self.button('Open Notes', lambda: self.launch(['saffroncore-notes'])))
        page.append(self.preference_choice(source, 'focus-duration', 'Focus duration', 'Used the next time you start Focus.', [(n, str(n) + ' minutes') for n in range(5, 121, 5)]))
        return page

    def search_preferences(self):
        page = self.heading('Ask SaffronCore', 'A small search window for apps, files and settings, with web searches in your browser.')
        source = settings('org.gnome.shell.extensions.saffroncore')
        group = box(spacing=18, style='card')
        group.append(self.preference_switch(source, 'search-files', 'Search file names', 'Search visible home folders without reading file contents. Hidden folders and symlinks are excluded.'))
        group.append(Gtk.Separator())
        group.append(self.preference_switch(source, 'search-web', 'Web search in browser', 'Submitted web queries open Bing in your browser. Local searches stay on this device.'))
        page.append(group)
        page.append(label('Super + K opens search. Enter opens the selected local result; choose Web or use Alt + Enter to search in your browser.', 'subtitle', True))
        page.append(self.button('Open Ask SaffronCore', lambda: self.launch(['saffroncore-compass'])))
        return page

    def security(self):
        page = self.heading('Security', 'Protection status from this computer. Keep Debian packages and SaffronCore up to date.')
        self.security_content = box(spacing=16, style='card')
        self.security_content.append(label('Reading security status…', 'subtitle'))
        page.append(self.security_content)
        page.append(self.button('Open package updates', lambda: self.go('packages')))
        page.append(self.button('Security and firewall guide', lambda: Gio.AppInfo.launch_default_for_uri('file:///usr/share/doc/saffroncore-desktop/SECURITY.md', None)))
        def collect():
            from security_status import snapshot as security_snapshot
            try:
                facts = security_snapshot()
            except Exception:
                facts = [('Status unavailable', 'Open the security guide or try again after restarting.')]
            GLib.idle_add(self.show_security, facts)
        threading.Thread(target=collect, daemon=True).start()
        return page

    def show_security(self, facts):
        while child := self.security_content.get_first_child():
            self.security_content.remove(child)
        for title, text in facts:
            item = box(spacing=5)
            item.append(label(title, 'card-heading'))
            item.append(label(text, 'subtitle', True))
            self.security_content.append(item)
        return False

    def taskbar(self):
        page = self.heading('Taskbar', 'Drag pinned apps to rearrange them. Right-click an app to pin, unpin or move it.')
        source = settings('org.gnome.shell.extensions.saffroncore')
        group = box(spacing=18, style='card')
        group.append(self.preference_choice(source, 'taskbar-icon-size', 'Icon size', 'Change the size of the taskbar and its icons.', [(n, str(n) + ' px') for n in range(24, 49)]))
        group.append(Gtk.Separator())
        group.append(self.preference_choice(source, 'taskbar-alignment', 'App alignment', 'Place the app strip in the center or on the left.', [('center', 'Center'), ('left', 'Left')]))
        group.append(Gtk.Separator())
        group.append(self.preference_switch(source, 'taskbar-translucent', 'Translucent background', 'Turn off for a solid taskbar.'))
        group.append(Gtk.Separator())
        group.append(self.preference_switch(source, 'taskbar-search-label', 'Show search label', 'Display “Ask SaffronCore” beside the search icon.'))
        page.append(group)
        pinned = box(spacing=12, style='card')
        pinned.append(label('Pinned apps', 'card-heading'))
        self._pinned_list = box(spacing=6)
        pinned.append(self._pinned_list)
        self._pinned_settings = pinned_settings()
        ident = self._pinned_settings.connect('changed::favorite-apps', lambda *_: self.refresh_pinned())
        self._setting_connections.append((self._pinned_settings, ident))
        self.refresh_pinned()
        applications = sorted([app for app in Gio.AppInfo.get_all() if app.should_show() and app.get_id()], key=lambda app: app.get_display_name().casefold())
        add_row = box(False, 10)
        picker = Gtk.DropDown.new_from_strings([app.get_display_name() for app in applications])
        picker.set_enable_search(True)
        picker.set_hexpand(True)
        add_row.append(picker)
        def pin():
            index = picker.get_selected()
            if index >= len(applications): return
            app_id = applications[index].get_id()
            ids = self._pinned_settings.get_strv('favorite-apps')
            if app_id not in ids:
                self._pinned_settings.set_strv('favorite-apps', ids + [app_id])
        add_row.append(self.button('Pin app', pin))
        pinned.append(add_row)
        page.append(pinned)
        return page

    def refresh_pinned(self):
        while child := self._pinned_list.get_first_child():
            self._pinned_list.remove(child)
        ids = self._pinned_settings.get_strv('favorite-apps')
        for index, app_id in enumerate(ids):
            app = desktop_app(app_id)
            row = box(False, 10)
            if app and app.get_icon():
                icon = Gtk.Image.new_from_gicon(app.get_icon())
                icon.set_pixel_size(24)
                row.append(icon)
            name = label(app.get_display_name() if app else app_id)
            name.set_hexpand(True)
            name.set_ellipsize(Pango.EllipsizeMode.END)
            row.append(name)
            def move(ident, delta):
                current = self._pinned_settings.get_strv('favorite-apps')
                if ident not in current: return
                old = current.index(ident)
                new = old + delta
                if 0 <= new < len(current):
                    current[old], current[new] = current[new], current[old]
                    self._pinned_settings.set_strv('favorite-apps', current)
            for glyph, title, delta in [('go-up-symbolic', 'Move earlier', -1), ('go-down-symbolic', 'Move later', 1)]:
                button = Gtk.Button(icon_name=glyph, tooltip_text=title)
                button.set_sensitive(0 <= index + delta < len(ids))
                button.connect('clicked', lambda _, ident=app_id, d=delta: move(ident, d))
                row.append(button)
            remove = Gtk.Button(icon_name='window-close-symbolic', tooltip_text='Unpin app')
            remove.connect('clicked', lambda _, ident=app_id: self._pinned_settings.set_strv('favorite-apps', [item for item in self._pinned_settings.get_strv('favorite-apps') if item != ident]))
            row.append(remove)
            self._pinned_list.append(row)

    def set_look(self, file, scheme):
        interface = settings('org.gnome.desktop.interface')
        interface.set_string('color-scheme', scheme)
        interface.set_string('gtk-theme', 'Adwaita-dark' if scheme == 'prefer-dark' else 'Adwaita')
        interface.set_string('icon-theme', 'SaffronCore')
        background = settings('org.gnome.desktop.background')
        uri = 'file:///usr/share/backgrounds/saffroncore/' + file
        background.set_string('picture-uri', uri)
        background.set_string('picture-uri-dark', uri)
        self.notify('Appearance updated')

    def hardware(self):
        page = self.heading('About this device', 'SaffronCore ' + VERSION + ' · ' + CHANNEL.title())
        page.append(self.navigation_card('SaffronCore updates', 'Check for a new desktop release', 'saffroncore-release-update', lambda: self.go('updates')))
        self.hardware_content = box(spacing=18)
        page.append(self.hardware_content)
        self.hardware_content.append(label('Reading your hardware…', 'subtitle'))
        actions = box(False, 12)
        actions.append(self.button('Refresh hardware', self.refresh_hardware))
        actions.append(self.button('Power settings', lambda: self.device_panel(('power',))))
        actions.append(self.button('System monitor', lambda: self.launch(['gnome-system-monitor'])))
        page.append(actions)
        foundation = 'Built on Debian 13 with the SaffronCore native Wayland desktop.' if os.environ.get('XDG_SESSION_DESKTOP') == 'saffroncore-native' else 'Built on Debian 13 and GNOME 48.'
        page.append(label(foundation+' SaffronCore provides the desktop, Home, Ask, Notes and update experience. Profiles depend on your firmware and drivers.', 'caption', True))
        self.refresh_hardware()
        return page

    def refresh_hardware(self):
        def work():
            facts = snapshot()
            GLib.idle_add(self.show_hardware, facts)
        threading.Thread(target=work, daemon=True).start()

    def show_hardware(self, facts):
        parent = self.hardware_content
        while parent.get_first_child():
            parent.remove(parent.get_first_child())
        metrics = Gtk.Box(spacing=12, homogeneous=True)
        for value, name in [(facts['vendor'], 'Processor family'), (str(facts['threads']), 'Logical processors'), (str(facts['memory_gib']) + ' GB', 'Usable memory')]:
            card = box(spacing=6, style='card')
            card.append(label(value, 'metric'))
            card.append(label(name, 'caption'))
            metrics.append(card)
        parent.append(metrics)
        details = box(spacing=0, style='card')
        for name, value in [('Processor', facts['cpu']), ('Graphics', '\n'.join(facts['graphics'])), ('Graphics driver', ', '.join(facts['graphics_drivers']) or 'Not exposed'), ('CPU scaling', facts['scaling_driver']), ('Microcode revision', facts['microcode']), ('Kernel', facts['kernel'])]:
            row = box(False, 15, 'fact')
            key = label(name, 'caption')
            key.set_size_request(115, -1)
            row.append(key)
            val = label(value, None, True)
            val.set_hexpand(True)
            val.set_selectable(True)
            row.append(val)
            details.append(row)
        parent.append(details)
        power = box(spacing=12, style='card')
        power.append(label('Power profile', 'card-heading'))
        power.append(label('Current: ' + facts['power_profile'], 'subtitle'))
        choices = Gtk.Box(spacing=10, homogeneous=True)
        available = facts['power_profiles']
        for profile, title in [('power-saver', 'Quiet'), ('balanced', 'Balanced'), ('performance', 'Performance')]:
            button = self.button(title, lambda p=profile: self.set_power(p), profile == facts['power_profile'])
            button.set_sensitive(profile + ':' in available)
            choices.append(button)
        power.append(choices)
        parent.append(power)
        parent.append(label('Intel and AMD microcode, Mesa graphics, compressed-memory swap and firmware updates are included. Hardware selects the appropriate drivers.', 'caption', True))
        return False

    def set_power(self, profile):
        def work():
            try:
                result = subprocess.run(['powerprofilesctl', 'set', profile], capture_output=True, text=True, timeout=10)
                message = 'Power profile changed' if result.returncode == 0 else 'Profile unavailable: ' + result.stderr.strip()[:140]
            except (OSError, subprocess.TimeoutExpired):
                message = 'The power profile service is unavailable'
            GLib.idle_add(self.notify, message)
            self.refresh_hardware()
        threading.Thread(target=work, daemon=True).start()

    def shortcuts(self):
        page = self.heading('Keyboard shortcuts', 'Open apps, switch desktops and control your workspace.')
        page.append(self.card('Meet Ask SaffronCore', 'Press Super + K to find apps, files and settings. Choose Web or press Alt + Enter to search Bing in your browser.', 'saffroncore-compass', 'Try Ask SaffronCore', lambda: self.shell_action('OpenCompass')))
        shortcuts = box(spacing=0, style='card')
        native = os.environ.get('XDG_SESSION_DESKTOP') == 'saffroncore-native'
        bindings = [('Ask SaffronCore', 'Super + K'), ('Reveal Productivity Bar', 'Super + B'), ('Open Notes', 'Super + N'), ('App library', 'Super + A'), ('Find apps, files and settings', 'Super, then type'), ('Switch between applications', 'Alt + Tab'), ('Move between workspaces', 'Super + Alt + ← / →'), ('See your workspaces', 'Super'), ('Tile a window left or right', 'Super + ← / →'), ('Take a screenshot or recording', 'Print Screen'), ('Open a terminal', 'Ctrl + Alt + T'), ('Lock your desktop', 'Super + L'), ('Quick settings', 'Super + S')]
        if native:
            bindings = [('Ask SaffronCore', 'Super + K'), ('Reveal Productivity Bar', 'Super + B'),
                ('Open Home', 'Super + I'), ('Open Notes', 'Super + N'), ('App library', 'Super + A'),
                ('Spaces', 'Super + E or Super + W'), ('Switch between applications', 'Alt + Tab'),
                ('Move between workspaces', 'Ctrl + Super + ← / →'),
                ('Move a window to another workspace', 'Ctrl + Shift + Super + ← / →'),
                ('Tile a window left or right', 'Super + ← / →'), ('Maximize a window', 'Super + ↑'),
                ('Restore a window', 'Super + ↓'), ('Open a terminal', 'Super + Enter'),
                ('Lock your desktop', 'Super + L'), ('Control Center', 'Super + S')]
        for name, keys in bindings:
            row = box(False, 14, 'fact')
            desc = label(name, None, True)
            desc.set_hexpand(True)
            row.append(desc)
            row.append(label(keys, 'keycap'))
            shortcuts.append(row)
        page.append(shortcuts)
        page.append(label('Super is the Windows key on most PC keyboards. '+
            ('Swipe horizontally with three fingers to switch workspaces; use two fingers to page the app library.' if native
             else 'On a touchpad, swipe up with three fingers for the overview.'), 'subtitle', True))
        if not native:
            page.append(self.button('Customize keyboard shortcuts', lambda: self.launch(['gnome-control-center', 'keyboard'])))
        return page


if __name__ == '__main__':
    app = SaffronCore()
    sys.exit(app.run(sys.argv))
