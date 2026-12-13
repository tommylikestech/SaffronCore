"""Per-user application defaults and accessibility controls for Home."""
from gi.repository import Adw, Gio, GLib, Gtk


class SettingsDialog(Adw.Dialog):
    def __init__(self, title):
        super().__init__(title=title, content_width=550, content_height=570)
        self.add_css_class('native-device-settings')
        self.closed = False
        self.connect('closed', self.cleanup)
        toolbar = Adw.ToolbarView()
        toolbar.add_top_bar(Adw.HeaderBar())
        self.page = Adw.PreferencesPage()
        toolbar.set_content(self.page)
        self.set_child(toolbar)

    def cleanup(self, *_):
        self.closed = True


class ApplicationsDialog(SettingsDialog):
    def __init__(self):
        super().__init__('Default applications')
        group = Adw.PreferencesGroup(title='Open with', description=(
            'Choose which applications open common files and links for your account. '
            'Use Open With in Files for other file types.'))
        self.page.add(group)
        self.rows = {}
        for title, kind in (('Web links', 'x-scheme-handler/https'), ('HTTP links', 'x-scheme-handler/http'),
                            ('Email links', 'x-scheme-handler/mailto'), ('Text files', 'text/plain'),
                            ('PDF documents', 'application/pdf'), ('Photos', 'image/jpeg'),
                            ('Music', 'audio/mpeg'), ('Videos', 'video/mp4')):
            apps = sorted((a for a in Gio.AppInfo.get_all_for_type(kind) if a.should_show() and a.get_id()),
                          key=lambda a: a.get_display_name().casefold())
            current = Gio.AppInfo.get_default_for_type(kind, False)
            if current and current.get_id() not in {a.get_id() for a in apps}:
                apps.insert(0, current)
            if not apps:
                continue
            model = Gtk.StringList.new([a.get_display_name() for a in apps])
            row = Adw.ComboRow(title=title, model=model)
            row.set_selected(next((i for i,a in enumerate(apps) if current and a.equal(current)),
                                  Gtk.INVALID_LIST_POSITION))
            row.connect('notify::selected', self.choose, kind, apps)
            self.rows[kind] = row
            group.add(row)

    def choose(self, row, _prop, kind, apps):
        index = row.get_selected()
        if index < len(apps):
            try:
                apps[index].set_as_default_for_type(kind)
                row.set_subtitle('')
            except GLib.Error:
                row.set_selected(Gtk.INVALID_LIST_POSITION)
                row.set_subtitle('Could not save this choice. Try another application.')


class AccessibilityDialog(SettingsDialog):
    def __init__(self):
        super().__init__('Accessibility')
        group = Adw.PreferencesGroup(title='Visibility and motion',
            description='Applications can override system preferences. Adjust fonts and the pointer in Appearance.')
        self.page.add(group)
        self.interface = Gio.Settings.new('org.gnome.desktop.interface')
        self.reduce = Adw.SwitchRow(title='Reduce motion',
            subtitle='Use shorter or instant transitions in the desktop and supported apps.')
        self.interface.bind('enable-animations', self.reduce, 'active', Gio.SettingsBindFlags.INVERT_BOOLEAN)
        group.add(self.reduce)
        self.blink = Adw.SwitchRow(title='Blink text cursor')
        self.interface.bind('cursor-blink', self.blink, 'active', Gio.SettingsBindFlags.DEFAULT)
        group.add(self.blink)
        self.scale = Adw.SpinRow.new_with_range(0.75, 2.0, 0.05)
        self.scale.set_title('Text size multiplier')
        self.scale.set_digits(2)
        self.interface.bind('text-scaling-factor', self.scale, 'value', Gio.SettingsBindFlags.DEFAULT)
        group.add(self.scale)

    def cleanup(self, *_):
        for widget, key in ((self.reduce,'active'), (self.blink,'active'), (self.scale,'value')):
            Gio.Settings.unbind(widget, key)
        super().cleanup()
