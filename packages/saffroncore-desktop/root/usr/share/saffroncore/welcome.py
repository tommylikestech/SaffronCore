#!/usr/bin/python3
"""SaffronCore's native GTK 4 welcome and hardware control center."""
import subprocess
import sys
import threading
from pathlib import Path

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango
from hardware import snapshot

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
        self.add_main_option('first-run', 0, GLib.OptionFlags.NONE, GLib.OptionArg.NONE, 'Show once after first login', None)
        self.window = None
        self.requested_page = 'home'
        self._focus_timer = 0
        self._setting_connections = []
        self.connect('command-line', self.command_line)
        self.connect('activate', self.activate)
        self.connect('shutdown', self.cleanup)

    def command_line(self, _, command):
        options = command.get_options_dict()
        state = Path(GLib.get_user_state_dir()) / 'saffroncore' / 'welcomed'
        if options.contains('first-run') and state.exists():
            return 0
        page = options.lookup_value('page', None)
        self.requested_page = page.unpack() if page else 'home'
        self.activate()
        return 0

    def cleanup(self, *_):
        if self._focus_timer:
            GLib.Source.remove(self._focus_timer)
        if getattr(self, '_look_id', 0):
            self._interface.disconnect(self._look_id)
        for source, ident in self._setting_connections:
            source.disconnect(ident)
        self._setting_connections = []

    def activate(self, *_):
        if self.window:
            self.nav.select_row(self.rows.get(self.requested_page, self.rows['home']))
            self.window.present()
            return
        state = Path(GLib.get_user_state_dir()) / 'saffroncore' / 'welcomed'
        state.parent.mkdir(parents=True, exist_ok=True)
        state.touch()
        css = Gtk.CssProvider()
        css.load_from_path(str(DATA / 'welcome.css'))
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.window = Adw.ApplicationWindow(application=self, title='SaffronCore Home · Customize your desktop', default_width=1000, default_height=690)
        self.window.set_size_request(790, 560)
        self.window.add_css_class('saffroncore')
        self.toast = Adw.ToastOverlay()
        self.window.set_content(self.toast)
        outer = box(spacing=0)
        self.toast.set_child(outer)
        header = Adw.HeaderBar()
        header.set_title_widget(label('SaffronCore Home', 'caption'))
        compass = Gtk.Button(icon_name='saffroncore-compass', tooltip_text='Ask SaffronCore · Super + K')
        compass.connect('clicked', lambda *_: self.shell_action('OpenCompass'))
        header.pack_end(compass)
        if Path('/run/live/medium/live/filesystem.squashfs').exists():
            header.pack_end(self.button('Install SaffronCore', lambda: self.launch(['calamares-install-debian']), True))
        outer.append(header)
        body = box(False, 0)
        body.set_vexpand(True)
        outer.append(body)
        sidebar = box(spacing=0, style='sidebar')
        sidebar.set_size_request(206, -1)
        body.append(sidebar)
        brand = box(False, 10)
        margins(brand, 24)
        icon = Gtk.Image.new_from_icon_name('saffroncore')
        icon.set_pixel_size(36)
        brand.append(icon)
        brand.append(label('SaffronCore', 'brand'))
        sidebar.append(brand)
        self.nav = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        sidebar.append(self.nav)
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=180)
        self.stack.set_hexpand(True)
        body.append(self.stack)
        pages = [('home', 'Home', 'go-home-symbolic', self.home),
                 ('appearance', 'Appearance', 'applications-graphics-symbolic', self.appearance),
                 ('widgets', 'Widgets', 'preferences-desktop-display-symbolic', self.widgets),
                 ('taskbar', 'Taskbar', 'view-grid-symbolic', self.taskbar),
                 ('productivity', 'Productivity Bar', 'audio-x-generic-symbolic', self.productivity),
                 ('search', 'Search', 'system-search-symbolic', self.search_preferences),
                 ('security', 'Security', 'security-high-symbolic', self.security),
                 ('hardware', 'System', 'computer-symbolic', self.hardware),
                 ('shortcuts', 'Shortcuts', 'input-keyboard-symbolic', self.shortcuts)]
        self.rows = {}
        self._pages = {}
        for key, name, glyph, create in pages:
            row = Gtk.ListBoxRow()
            line = box(False, 12)
            line.append(Gtk.Image.new_from_icon_name(glyph))
            line.append(label(name))
            row.set_child(line)
            row.key = key
            self.nav.append(row)
            self.rows[key] = row
            scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
            self._pages[key] = (scroll, create)
            self.stack.add_named(scroll, key)
        self.nav.connect('row-selected', self.select_page)
        self.nav.select_row(self.rows.get(self.requested_page, self.rows['home']))
        spacer = box()
        spacer.set_vexpand(True)
        sidebar.append(spacer)
        footer = box(spacing=7)
        margins(footer, 24)
        footer.append(label('VERSION ' + VERSION, 'eyebrow'))
        footer.append(label(CHANNEL.upper(), 'footer'))
        footer.append(label('Intel + AMD · x86-64', 'footer'))
        footer.append(label('Built on Debian 13', 'footer'))
        footer.append(label('Keep your system up to date', 'footer'))
        sidebar.append(footer)
        self._interface = settings('org.gnome.desktop.interface')
        self._look_id = self._interface.connect('changed::color-scheme', lambda *_: self.apply_app_look())
        self.apply_app_look()
        self.window.present()

    def select_page(self, _, row):
        if row is None:
            return
        scroll, create = self._pages[row.key]
        if scroll.get_child() is None:
            content = create()
            margins(content, 28)
            scroll.set_child(content)
        self.stack.set_visible_child_name(row.key)
        if self._focus_timer:
            GLib.Source.remove(self._focus_timer)
            self._focus_timer = 0
        if row.key == 'home':
            self.update_focus()

    def apply_app_look(self):
        light = self._interface.get_string('color-scheme') != 'prefer-dark'
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_LIGHT if light else Adw.ColorScheme.FORCE_DARK)
        if light:
            self.window.remove_css_class('night')
        else:
            self.window.add_css_class('night')

    def shell_action(self, method):
        def finished(connection, result):
            try:
                connection.call_finish(result)
            except GLib.Error:
                self.notify('Enable SaffronCore Desktop in Extensions to use Ask SaffronCore and Focus.')
        self.get_dbus_connection().call('org.gnome.Shell', '/org/saffroncore/Shell', 'org.saffroncore.Shell', method,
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
        page = self.heading('Customize your desktop', 'SaffronCore Home is where you make this desktop yours.')
        for entries in [
            [('Appearance','Wallpaper, colors and effects','applications-graphics-symbolic','appearance'),
             ('Taskbar','Pinned apps, size and alignment','view-grid-symbolic','taskbar')],
            [('Widgets','Choose what stays on your desktop','preferences-desktop-display-symbolic','widgets'),
             ('Productivity Bar','Visibility, media and Focus','audio-x-generic-symbolic','productivity')],
        ]:
            row = Gtk.Box(spacing=14, homogeneous=True)
            for title, description, icon, key in entries:
                row.append(self.card(title, description, icon, 'Customize', lambda k=key: self.nav.select_row(self.rows[k])))
            page.append(row)
        tools = box(False, 12)
        tools.append(self.button('Search settings', lambda: self.nav.select_row(self.rows['search'])))
        tools.append(self.button('System Update', lambda: self.launch(['saffroncore-system-update'])))
        tools.append(self.button('Open Notes', lambda: self.launch(['saffroncore-notes'])))
        page.append(tools)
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
        return page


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
        page = self.heading('Appearance', 'Choose a wallpaper, color scheme and desktop effects.')
        modes = Gtk.Box(spacing=14, homogeneous=True)
        for name, file, scheme in [('Orbit', 'orbit.svg', 'default'), ('Paper', 'paper.svg', 'default'), ('Night', 'night.svg', 'prefer-dark')]:
            card = box(spacing=12, style='card')
            preview = Gtk.Picture.new_for_filename('/usr/share/backgrounds/saffroncore/' + file)
            preview.set_content_fit(Gtk.ContentFit.COVER)
            preview.set_size_request(-1, 100)
            preview.set_can_shrink(True)
            card.append(preview)
            card.append(self.button(name, lambda f=file, s=scheme: self.set_look(f, s)))
            modes.append(card)
        page.append(modes)
        layouts = box(False, 12)
        layouts.append(self.button('Restore default appearance', lambda: self.launch(['/usr/bin/python3', '/usr/share/saffroncore/session.py', '--apply'])))
        layouts.append(self.button('Open app library', lambda: self.shell_action('OpenLibrary')))
        page.append(layouts)
        glass = settings('org.gnome.shell.extensions.blur-my-shell.panel')
        interface = settings('org.gnome.desktop.interface')
        toggles = box(spacing=20, style='card')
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
        detail = box(spacing=18, style='card')
        detail.append(self.preference_choice(interface, 'accent-color', 'Accent color', 'Used by supported apps and SaffronCore controls.', [(v, v.title()) for v in ['blue','teal','green','yellow','orange','red','pink','purple','slate']]))
        detail.append(self.preference_choice(interface, 'clock-format', 'Clock format', 'Taskbar and desktop clocks.', [('24h','24-hour'),('12h','12-hour')]))
        detail.append(self.preference_switch(interface, 'clock-show-date', 'Date in taskbar', 'Display the date next to the time.'))
        detail.append(self.preference_switch(interface, 'clock-show-weekday', 'Weekday in taskbar', 'Display the day of the week.'))
        detail.append(self.preference_switch(settings('org.gnome.desktop.calendar'), 'show-weekdate', 'Calendar week numbers', 'Show week numbers in the taskbar calendar.'))
        detail.append(self.preference_switch(settings('org.gnome.shell.extensions.saffroncore'), 'menu-effects', 'SaffronCore menu surfaces', 'Glass styling for quick settings and the calendar.'))
        page.append(detail)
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
        row = self.switch_row(title, subtitle, source.get_boolean(key), lambda value: source.set_boolean(key, value))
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
            (source.set_int if isinstance(value, int) else source.set_string)(key, value)
        dropdown.connect('notify::selected', write)
        ident = source.connect('changed::' + key, lambda *_: dropdown.set_selected(selection()))
        self._setting_connections.append((source, ident))
        row.append(dropdown)
        return row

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
        group.append(self.preference_switch(source, 'productivity-auto-hide', 'Hide while using apps', 'Keep it visible on the desktop. Move to the top edge to reveal it over an app.'))
        group.append(Gtk.Separator())
        group.append(self.preference_switch(source, 'productivity-notifications', 'Notifications from the bar', 'Banners expand from the bar and retreat when dismissed. Focus and notification settings still apply.'))
        group.append(Gtk.Separator())
        group.append(self.preference_choice(source, 'productivity-position', 'Position', 'Choose where it appears along the top edge.', [('left', 'Left'), ('center', 'Center'), ('right', 'Right')]))
        page.append(group)
        page.append(label('Press Super + B to reveal the bar with the keyboard. Tab moves between its controls; Escape closes it over an app. The bar stays out of fullscreen apps and multitasking.', 'subtitle', True))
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
        page.append(self.button('Check package updates', lambda: self.launch(['saffroncore-system-update', '--packages'])))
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
        self._pinned_settings = settings('org.gnome.shell')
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
            app = Gio.DesktopAppInfo.new(app_id)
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
        page = self.heading('System', 'Hardware information and available power profiles.')
        self.hardware_content = box(spacing=18)
        page.append(self.hardware_content)
        self.hardware_content.append(label('Reading your hardware…', 'subtitle'))
        actions = box(False, 12)
        actions.append(self.button('Refresh hardware', self.refresh_hardware))
        actions.append(self.button('Power settings', lambda: self.launch(['gnome-control-center', 'power'])))
        actions.append(self.button('System monitor', lambda: self.launch(['gnome-system-monitor'])))
        page.append(actions)
        page.append(label('Profiles depend on firmware and drivers. A virtual machine may expose fewer controls than a laptop.', 'caption', True))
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
        for name, keys in [('Ask SaffronCore', 'Super + K'), ('Reveal Productivity Bar', 'Super + B'), ('Open Notes', 'Super + N'), ('App library', 'Super + A'), ('Find apps, files and settings', 'Super, then type'), ('Switch between applications', 'Alt + Tab'), ('Move between workspaces', 'Super + Alt + ← / →'), ('See your workspaces', 'Super'), ('Tile a window left or right', 'Super + ← / →'), ('Take a screenshot or recording', 'Print Screen'), ('Open a terminal', 'Ctrl + Alt + T'), ('Lock your desktop', 'Super + L'), ('Quick settings', 'Super + S')]:
            row = box(False, 14, 'fact')
            desc = label(name, None, True)
            desc.set_hexpand(True)
            row.append(desc)
            row.append(label(keys, 'keycap'))
            shortcuts.append(row)
        page.append(shortcuts)
        page.append(label('Super is the Windows key on most PC keyboards. On a touchpad, swipe up with three fingers for the overview.', 'subtitle', True))
        page.append(self.button('Customize keyboard shortcuts', lambda: self.launch(['gnome-control-center', 'keyboard'])))
        return page


if __name__ == '__main__':
    app = SaffronCore()
    app.run(sys.argv)
