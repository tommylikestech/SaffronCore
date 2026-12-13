"""Home power controls using the same native services as Control Center.

GPL-3.0-or-later, SaffronCore Project 2026.
"""
from gi.repository import Adw, Gio, Gtk
from brightness import Brightness
from services import Services, value


class PowerDialog(Adw.Dialog):
    def __init__(self, open_lock_settings):
        super().__init__(title='Power & battery', content_width=560, content_height=600)
        self.add_css_class('native-device-settings')
        self.closed = self.updating = False
        self.services = None
        self.names = []
        self.connect('closed', lambda *_: self.cleanup())
        toolbar = Adw.ToolbarView()
        self.set_child(toolbar)
        header = Adw.HeaderBar()
        refresh = Gtk.Button(icon_name='view-refresh-symbolic', tooltip_text='Refresh power information')
        refresh.connect('clicked', lambda *_: self.refresh())
        header.pack_end(refresh)
        toolbar.add_top_bar(header)
        self.error = Adw.Banner(title='', revealed=False)
        toolbar.add_top_bar(self.error)
        page = Adw.PreferencesPage()
        toolbar.set_content(page)
        status = Adw.PreferencesGroup(title='Power status')
        page.add(status)
        self.battery = Adw.ActionRow(title='Reading power information…', use_markup=False)
        self.battery.set_subtitle_lines(3)
        self.icon = Gtk.Image(icon_name='battery-symbolic', pixel_size=36)
        self.battery.add_prefix(self.icon)
        status.add(self.battery)
        self.level = Gtk.LevelBar(min_value=0, max_value=100, visible=False)
        self.level.update_property([Gtk.AccessibleProperty.LABEL], ['Battery charge'])
        self.level.set_margin_top(12)
        status.add(self.level)
        self.brightness = Brightness()
        status.add(self.brightness)
        mode = Adw.PreferencesGroup(title='Power mode', description='Available modes depend on your hardware and drivers.')
        page.add(mode)
        self.profile = Adw.ComboRow(title='Mode', use_markup=False)
        self.profile.connect('notify::selected', self.select_profile)
        mode.add(self.profile)
        self.detail = Adw.ActionRow(title='Reading available modes…', use_markup=False)
        self.detail.set_title_lines(3)
        self.detail.set_subtitle_lines(3)
        mode.add(self.detail)
        desktop = Adw.PreferencesGroup(title='Desktop')
        page.add(desktop)
        self.percentage = Adw.SwitchRow(title='Battery percentage', subtitle='Show the remaining charge in the Shelf.', use_markup=False)
        self.interface = Gio.Settings.new('org.gnome.desktop.interface')
        self.interface.bind('show-battery-percentage', self.percentage, 'active', Gio.SettingsBindFlags.DEFAULT)
        desktop.add(self.percentage)
        lock = Adw.ActionRow(title='Screen locking', subtitle='Choose when this desktop locks after inactivity.',
                            use_markup=False, activatable=True)
        lock.add_suffix(Gtk.Image.new_from_icon_name('go-next-symbolic'))
        def open_lock(*_):
            self.close()
            open_lock_settings()
        lock.connect('activated', open_lock)
        desktop.add(lock)
        self.refresh()

    def refresh(self):
        if self.closed:
            return
        self.brightness.refresh()
        if self.services:
            self.services.close()
        # This view starts neither NetworkManager discovery nor audio subprocesses.
        self.services = Services(self.render, network=False, audio=False)
        self.render()

    def render(self):
        if self.closed:
            return
        self.updating = True
        try:
            services = self.services
            battery = services.battery_data
            available = battery['available']
            self.battery.set_title(battery['label'])
            self.battery.set_subtitle(battery['detail'])
            self.icon.set_from_icon_name(battery['icon'])
            self.icon.set_visible(battery['present'] or not available)
            self.percentage.set_visible(battery['present'] or not available)
            self.level.set_visible(available and battery['present'])
            if available and battery['present']:
                self.level.set_value(value(services.battery, 'Percentage', 0))
            names = services.profiles()
            if self.names != names:
                self.names = names
                titles = {'power-saver':'Power Saver', 'balanced':'Balanced', 'performance':'Performance'}
                self.profile.set_model(Gtk.StringList.new([titles[name] for name in names]))
            active = value(services.power, 'ActiveProfile', '')
            # Do not overwrite the user's selection with the old cached profile
            # inside its notification callback while the D-Bus change is pending.
            if not services.power_busy:
                self.profile.set_selected(names.index(active) if active in names else Gtk.INVALID_LIST_POSITION)
            self.profile.set_sensitive(bool(names) and not services.power_busy)
            description = {'power-saver':'Reduce power use and background performance.',
                           'balanced':'Balance responsiveness and power use.',
                           'performance':'Favor performance when your hardware supports it.'}
            title = description.get(active, 'Power modes are unavailable on this device.') if names else 'Power modes are unavailable on this device.'
            self.detail.set_title('Applying power mode…' if services.power_busy else title)
            degraded = value(services.power, 'PerformanceDegraded', '') if names else ''
            reasons = {'lap-detected':'Performance is limited while the device is on your lap.',
                       'high-operating-temperature':'Performance is limited by the device temperature.'}
            self.detail.set_subtitle(reasons.get(degraded, 'The system is temporarily limiting performance.') if degraded else '')
            self.error.set_title('Could not change the power mode. Please try again.' if services.error.startswith('Power mode:')
                                 else 'Power information could not be read. Try Refresh.')
            self.error.set_revealed(bool(services.error))
        finally:
            self.updating = False

    def select_profile(self, row, _property):
        index = row.get_selected()
        if not self.updating and not self.services.power_busy and index < len(self.names):
            self.services.set_profile(self.names[index])

    def cleanup(self):
        if self.closed:
            return
        self.closed = True
        self.brightness.close()
        Gio.Settings.unbind(self.percentage, 'active')
        if self.services:
            self.services.close()
