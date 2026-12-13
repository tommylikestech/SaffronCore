"""Home typing preferences shared with the native compositor and GNOME fallback.

GPL-3.0-or-later, SaffronCore Project 2026.
"""
from gi.repository import Adw, Gio, Gtk
from keyboard_layouts import LayoutGroup


class KeyboardDialog(Adw.Dialog):
    def __init__(self):
        super().__init__(title='Keyboard', content_width=560, content_height=600)
        self.add_css_class('native-device-settings')
        self.closed = False
        self.updating = False
        self.handlers = []
        self.connect('closed', lambda *_: self.cleanup())
        self.settings = Gio.Settings.new('org.gnome.desktop.peripherals.keyboard')
        toolbar = Adw.ToolbarView()
        self.set_child(toolbar)
        toolbar.add_top_bar(Adw.HeaderBar())
        page = Adw.PreferencesPage()
        toolbar.set_content(page)
        self.layouts = LayoutGroup()
        page.add(self.layouts)
        group = Adw.PreferencesGroup(title='Typing', description='Changes apply immediately. Try them in the field below.')
        page.add(group)
        self.repeat = Adw.SwitchRow(title='Repeat keys', subtitle='Repeat a character when its key is held down.', use_markup=False)
        group.add(self.repeat)
        self.settings.bind('repeat', self.repeat, 'active', Gio.SettingsBindFlags.DEFAULT)
        self.delay = Adw.SpinRow.new_with_range(1, 2000, 50)
        self.delay.set_title('Delay (ms)')
        self.delay.set_subtitle('How long to hold a key before it repeats.')
        self.interval = Adw.SpinRow.new_with_range(1, 1000, 5)
        self.interval.set_title('Repeat interval (ms)')
        self.interval.set_subtitle('A smaller interval repeats characters faster.')
        group.add(self.delay)
        group.add(self.interval)
        self.render()
        self.delay.connect('notify::value', self.write_value, 'delay')
        self.interval.connect('notify::value', self.write_value, 'repeat-interval')
        self.handlers = [self.settings.connect('changed', self.render),
                         self.settings.connect('writable-changed', self.render)]
        test_group = Adw.PreferencesGroup(title='Try your settings')
        page.add(test_group)
        self.test_entry = Adw.EntryRow(title='Type here to test')
        test_group.add(self.test_entry)
        layout = Adw.PreferencesGroup(title='Desktop shortcuts',
            description='Custom shortcut editing still uses the GNOME session in this preview.')
        page.add(layout)
        for title, key in (('App Library','Super + A'), ('Spaces','Super + E'),
                           ('Ask SaffronCore','Super + K'), ('Control Center','Super + S'),
                           ('Home','Super + I'), ('Lock screen','Super + L')):
            row = Adw.ActionRow(title=title, use_markup=False)
            row.add_suffix(Gtk.Label(label=key))
            layout.add(row)

    def render(self, *_):
        if self.closed:
            return
        self.updating = True
        try:
            enabled = self.settings.get_boolean('repeat')
            for row, key, normal_max in ((self.delay, 'delay', 2000),
                                         (self.interval, 'repeat-interval', 1000)):
                current = self.settings.get_uint(key)
                # Preserve unusual existing values on open, rather than saving
                # a widget's clamped default back into the user's preferences.
                row.get_adjustment().set_lower(min(1, current))
                row.get_adjustment().set_upper(max(normal_max, current))
                row.set_value(current)
                row.set_sensitive(enabled and self.settings.is_writable(key))
        finally:
            self.updating = False

    def write_value(self, row, _property, key):
        if not self.closed and not self.updating:
            if not self.settings.set_uint(key, round(row.get_value())):
                self.render()

    def cleanup(self):
        if self.closed:
            return
        self.closed = True
        for handler in self.handlers:
            self.settings.disconnect(handler)
        self.handlers.clear()
        self.layouts.cleanup()
        Gio.Settings.unbind(self.repeat, 'active')
        self.test_entry.set_text('')
