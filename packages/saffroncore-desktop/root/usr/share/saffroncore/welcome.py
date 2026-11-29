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
        self.window = Adw.ApplicationWindow(application=self, title='SaffronCore Home', default_width=1040, default_height=660)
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
        pages = [('home', 'Home', 'go-home-symbolic', self.home), ('appearance', 'Scenes', 'applications-graphics-symbolic', self.appearance), ('hardware', 'System', 'computer-symbolic', self.hardware), ('shortcuts', 'Field guide', 'input-keyboard-symbolic', self.shortcuts)]
        self.rows = {}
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
            content = create()
            margins(content, 28)
            scroll.set_child(content)
            self.stack.add_named(scroll, key)
        self.nav.connect('row-selected', lambda _, row: self.stack.set_visible_child_name(row.key) if row else None)
        self.nav.select_row(self.rows.get(self.requested_page, self.rows['home']))
        spacer = box()
        spacer.set_vexpand(True)
        sidebar.append(spacer)
        footer = box(spacing=7)
        margins(footer, 24)
        footer.append(label('VERSION 1', 'eyebrow'))
        footer.append(label('FIRST RELEASE', 'footer'))
        footer.append(label('Intel + AMD · x86-64', 'footer'))
        footer.append(label('Built on Debian 13', 'footer'))
        footer.append(label('Experimental · use at your own risk', 'footer'))
        sidebar.append(footer)
        self._interface = settings('org.gnome.desktop.interface')
        self._look_id = self._interface.connect('changed::color-scheme', lambda *_: self.apply_app_look())
        self.apply_app_look()
        self.window.present()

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
        page = box(spacing=20)
        now = GLib.DateTime.new_now_local()
        hour = now.get_hour()
        greeting = 'Good morning.' if hour < 12 else 'Good afternoon.' if hour < 18 else 'Good evening.'
        head = box(spacing=7)
        head.append(label(now.format('%A, %B %e').upper(), 'eyebrow'))
        head.append(label(greeting, 'page-title'))
        head.append(label('A quieter space for your day.', 'subtitle'))
        page.append(head)
        tools = box(False, 16)
        launch = box(spacing=12, style='launch-card')
        launch.set_hexpand(True)
        launch.append(label('ASK SAFFRONCORE', 'eyebrow'))
        launch.append(label('Less noise.\nMore room.', 'launch-title'))
        launch.append(label('Search the web or open an app.\nOne place to begin.', 'hero-copy', True))
        row = box(False, 12)
        row.append(self.button('Ask SaffronCore', lambda: self.shell_action('OpenCompass'), True))
        row.append(label('Super + K', 'keycap'))
        launch.append(row)
        tools.append(launch)
        focus = box(spacing=10, style='focus-card')
        focus.set_size_request(208, -1)
        focus.append(label('FOCUS', 'eyebrow'))
        self.focus_counter = label('25:00', 'focus-clock')
        focus.append(self.focus_counter)
        focus.append(label('One thing at a time.', 'card-heading'))
        note = label('Pause notification banners.\nLet everything else wait.', 'subtitle', True)
        note.set_vexpand(True)
        focus.append(note)
        self.focus_button = self.button('Start focus', lambda: self.shell_action('ToggleFocus'))
        focus.append(self.focus_button)
        tools.append(focus)
        page.append(tools)
        self._focus_settings = settings('org.gnome.shell.extensions.saffroncore')
        self._focus_timer = GLib.timeout_add_seconds(1, self.update_focus)
        self.update_focus()
        cards = Gtk.Box(spacing=16, homogeneous=True)
        cards.append(self.card('A thought, kept.', 'Local notes and a checklist for your day.', 'saffroncore-notes', 'Open Notes', lambda: self.launch(['saffroncore-notes'])))
        cards.append(self.card('Know your machine', 'Hardware facts and power profiles, in reach.', 'computer-symbolic', 'Open system', lambda: self.nav.select_row(self.rows['hardware'])))
        page.append(cards)
        bottom = box(False, 16, 'system-strip')
        words = box(spacing=4)
        words.set_hexpand(True)
        live = Path('/run/live/medium/live/filesystem.squashfs').exists()
        if live:
            words.append(label('Ready to make it yours?', 'card-heading'))
            words.append(label('You are exploring a temporary live session.', 'caption'))
            bottom.append(words)
            bottom.append(self.button('Install SaffronCore', lambda: self.launch(['calamares-install-debian']), True))
        else:
            words.append(label('SaffronCore Version 1 First Release', 'card-heading'))
            words.append(label('USB updates recommended. Online updates are experimental.', 'caption'))
            bottom.append(words)
            bottom.append(self.button('Software & updates', lambda: self.launch(['saffroncore-system-update'])))
        page.append(bottom)
        return page

    def update_focus(self):
        until = self._focus_settings.get_int64('focus-until') if self._focus_settings else 0
        seconds = max(0, until - GLib.get_real_time() // 1000000)
        self.focus_counter.set_text(f'{seconds // 60:02d}:{seconds % 60:02d}' if seconds else '25:00')
        self.focus_button.set_label('End focus' if seconds else 'Start focus')
        return True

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
        page = self.heading('Change the atmosphere.', 'Scenes bring the wallpaper, colors and app appearance together.')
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
        layouts.append(self.button('Apply SaffronCore signature look', lambda: self.launch(['/usr/bin/python3', '/usr/share/saffroncore/session.py', '--apply'])))
        layouts.append(self.button('Open app library', lambda: self.shell_action('OpenLibrary')))
        page.append(layouts)
        glass = settings('org.gnome.shell.extensions.blur-my-shell.panel')
        interface = settings('org.gnome.desktop.interface')
        toggles = box(spacing=20, style='card')
        toggles.append(self.switch_row('Frosted glass', 'Blur the panel, dock and overview. Turn off to reduce GPU work.', glass.get_boolean('blur') if glass else False, self.set_glass))
        toggles.append(Gtk.Separator())
        toggles.append(self.switch_row('Gentle motion', 'Smooth transitions when opening apps and moving between workspaces.', interface.get_boolean('enable-animations'), lambda enabled: interface.set_boolean('enable-animations', enabled)))
        desktop = settings('org.gnome.shell.extensions.saffroncore')
        if desktop:
            toggles.append(Gtk.Separator())
            cards_row = self.switch_row('Desktop cards', 'Clock, calendar and Focus behind your windows. Hidden on small displays.', desktop.get_boolean('show-desktop-cards'), lambda enabled: desktop.set_boolean('show-desktop-cards', enabled))
            desktop.bind('show-desktop-cards', cards_row.toggle, 'active', Gio.SettingsBindFlags.DEFAULT)
            toggles.append(cards_row)
            toggles.append(Gtk.Separator())
            bar_row = self.switch_row('Productivity Bar', 'Media controls and app activities beside the top-right clock.', desktop.get_boolean('show-productivity-bar'), lambda enabled: desktop.set_boolean('show-productivity-bar', enabled))
            desktop.bind('show-productivity-bar', bar_row.toggle, 'active', Gio.SettingsBindFlags.DEFAULT)
            toggles.append(bar_row)
        page.append(toggles)
        actions = box(False, 12)
        actions.append(self.button('More desktop settings', lambda: self.launch(['gnome-control-center', 'background'])))
        actions.append(self.button('Manage extensions', lambda: self.launch(['gnome-extensions-app'])))
        page.append(actions)
        page.append(label('Glass applies to the GNOME shell. App windows keep their native, readable surfaces.', 'caption', True))
        return page

    def set_layout(self, fixed):
        dock = settings('org.gnome.shell.extensions.dash-to-dock')
        if dock:
            dock.set_boolean('dock-fixed', fixed)
            dock.set_boolean('extend-height', False)
            dock.set_int('dash-max-icon-size', 44)
            self.notify('Signature dock enabled' if fixed else 'Dock hides when you need the space')

    def set_look(self, file, scheme):
        interface = settings('org.gnome.desktop.interface')
        interface.set_string('color-scheme', scheme)
        interface.set_string('gtk-theme', 'Adwaita-dark' if scheme == 'prefer-dark' else 'Adwaita')
        interface.set_string('icon-theme', 'SaffronCore')
        background = settings('org.gnome.desktop.background')
        uri = 'file:///usr/share/backgrounds/saffroncore/' + file
        background.set_string('picture-uri', uri)
        background.set_string('picture-uri-dark', uri)
        self.notify('Your desktop has a fresh look')

    def hardware(self):
        page = self.heading('Power, with a little perspective.', 'Real hardware information. Sensible defaults. You stay in control.')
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
        page = self.heading('Find your bearings.', 'Ask SaffronCore gets you started. Spaces keep things separate. Focus gives you room.')
        page.append(self.card('Meet Ask SaffronCore', 'Press Super + K from any app. Type a request and press Enter to search in your browser. Use the arrow keys to select local apps and actions below the web result.', 'saffroncore-compass', 'Try Ask SaffronCore', lambda: self.shell_action('OpenCompass')))
        shortcuts = box(spacing=0, style='card')
        for name, keys in [('Ask SaffronCore', 'Super + K'), ('Find apps, files and settings', 'Super, then type'), ('Switch between applications', 'Alt + Tab'), ('Move between workspaces', 'Super + Alt + ← / →'), ('See your workspaces', 'Super'), ('Tile a window left or right', 'Super + ← / →'), ('Take a screenshot or recording', 'Print Screen'), ('Open a terminal', 'Ctrl + Alt + T'), ('Lock your desktop', 'Super + L'), ('Quick settings', 'Super + S')]:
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
