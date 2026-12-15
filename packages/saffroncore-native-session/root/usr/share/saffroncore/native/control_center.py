"""SaffronCore's own Control Center, backed by real service state."""
import gi
gi.require_version('Gtk','4.0')
from gi.repository import Gtk, GLib
from services import value

from brightness import Brightness


class ControlCenter:
    def __init__(self, services, home, lock, logout, interface, network_settings=None, power_action=None):
        self.services = services
        self.interface = interface
        self.syncing = False
        self.volume_timer = 0
        self.button = Gtk.MenuButton(tooltip_text='Control Center')
        status = Gtk.Box(spacing=8)
        self.network_icon = Gtk.Image()
        self.audio_icon = Gtk.Image()
        self.battery_icon = Gtk.Image()
        self.percent = Gtk.Label()
        for widget in (self.network_icon,self.audio_icon,self.battery_icon,self.percent):
            status.append(widget)
        self.button.set_child(status)
        self.popover = Gtk.Popover()
        self.button.set_popover(self.popover)
        self.popover.connect('show', lambda *_: self.services.refresh_audio())
        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        panel.set_size_request(340,-1)
        heading = Gtk.Box(spacing=12)
        heading.append(Gtk.Label(label='Control Center', xalign=0, hexpand=True, css_classes=['title']))
        settings = Gtk.Button(icon_name='preferences-system-symbolic', tooltip_text='All settings in Home')
        settings.connect('clicked', lambda *_: (self.popover.popdown(),home()))
        heading.append(settings)
        panel.append(heading)
        network = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, css_classes=['control-card'])
        self.network_name = Gtk.Label(xalign=0, ellipsize=3, max_width_chars=35, css_classes=['control-title'])
        self.network_detail = Gtk.Label(xalign=0, css_classes=['caption'])
        network.append(self.network_name)
        network.append(self.network_detail)
        self.wifi_row = Gtk.Box(spacing=12)
        self.wifi_row.append(Gtk.Label(label='Wi-Fi', xalign=0, hexpand=True))
        self.wifi = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.wifi.connect('state-set',self.change_wifi)
        self.wifi_row.append(self.wifi)
        network.append(self.wifi_row)
        self.network_settings = Gtk.Button(label='Network settings', halign=Gtk.Align.START)
        self.network_settings.connect('clicked', lambda *_: (self.popover.popdown(), (network_settings or home)()))
        network.append(self.network_settings)
        panel.append(network)
        sound = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, css_classes=['control-card'])
        title = Gtk.Box()
        title.append(Gtk.Label(label='Sound',hexpand=True,xalign=0,css_classes=['control-title']))
        self.volume_label = Gtk.Label(css_classes=['caption'])
        title.append(self.volume_label)
        sound.append(title)
        volume = Gtk.Box(spacing=8)
        self.mute = Gtk.Button(tooltip_text='Mute or unmute sound')
        self.mute.connect('clicked',lambda *_:services.toggle_mute())
        volume.append(self.mute)
        self.volume = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,100,1)
        self.volume.set_hexpand(True)
        self.volume.set_draw_value(False)
        self.volume.update_property([Gtk.AccessibleProperty.LABEL],['Output volume'])
        self.volume.connect('value-changed',self.change_volume)
        volume.append(self.volume)
        sound.append(volume)
        panel.append(sound)
        self.brightness = Brightness()
        self.brightness.add_css_class('control-card')
        self.popover.connect('show', lambda *_: self.brightness.refresh())
        panel.append(self.brightness)
        power = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, css_classes=['control-card'])
        self.power_title = Gtk.Label(xalign=0,css_classes=['control-title'])
        self.power_detail = Gtk.Label(xalign=0,css_classes=['caption'])
        power.append(self.power_title)
        power.append(self.power_detail)
        self.profile = Gtk.DropDown()
        self.profile.update_property([Gtk.AccessibleProperty.LABEL],['Power mode'])
        self.profile.connect('notify::selected',self.change_profile)
        self.profile_names = []
        power.append(self.profile)
        panel.append(power)
        self.error = Gtk.Label(wrap=True,xalign=0,css_classes=['error'])
        panel.append(self.error)
        actions = Gtk.Box(spacing=8,homogeneous=True)
        lock_button = Gtk.Button(label='Lock')
        lock_button.connect('clicked',lambda *_:(self.popover.popdown(),lock()))
        logout_button = Gtk.Button(label='Log Out…')
        logout_button.connect('clicked',lambda *_:(self.popover.popdown(),logout()))
        actions.append(lock_button)
        actions.append(logout_button)
        panel.append(actions)
        if power_action:
            buttons = Gtk.Box(spacing=8, homogeneous=True)
            for action, label in (('reboot', 'Restart…'), ('poweroff', 'Shut Down…')):
                item = Gtk.Button(label=label)
                item.connect('clicked', lambda _, choice=action: (self.popover.popdown(), power_action(choice)))
                buttons.append(item)
            panel.append(buttons)
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True,
                                    max_content_height=620)
        scroll.set_child(panel)
        self.popover.set_child(scroll)
        self.update()

    def update(self):
        self.syncing = True
        try:
            network = self.services.network()
            battery = self.services.battery_data
            audio = self.services.audio
            self.network_icon.set_from_icon_name(network['icon'])
            sound_icon = ('audio-volume-muted-symbolic' if audio['muted'] or not audio['available'] else
                'audio-volume-high-symbolic' if audio['volume'] > 65 else 'audio-volume-medium-symbolic' if audio['volume'] > 25 else 'audio-volume-low-symbolic')
            self.audio_icon.set_from_icon_name(sound_icon)
            self.battery_icon.set_from_icon_name(battery['icon'])
            show_battery = battery['present']
            self.battery_icon.set_visible(show_battery)
            self.percent.set_label(battery['label'] if battery['present'] else '')
            self.percent.set_visible(battery['present'] and self.interface.get_boolean('show-battery-percentage'))
            self.button.set_tooltip_text('Control Center · '+network['detail']+
                (' · '+battery['label'] if show_battery else ''))
            self.network_name.set_label(network['label'])
            self.network_detail.set_label(network['detail'])
            self.wifi_row.set_visible(network['wifi'])
            self.network_settings.set_label('Wi-Fi networks' if network['wifi'] else 'Network settings')
            self.wifi.set_sensitive(network['hardware'])
            self.wifi.set_active(network['enabled'])
            self.wifi.set_state(network['enabled'])
            if network['wifi'] and not network['hardware']:
                self.network_detail.set_label('Wi-Fi is disabled by the hardware switch')
            self.volume.set_sensitive(audio['available'])
            self.mute.set_sensitive(audio['available'])
            if not self.volume_timer:
                self.volume.set_value(audio['volume'])
            self.mute.set_icon_name(sound_icon)
            self.volume_label.set_label(('Muted' if audio['muted'] else str(audio['volume'])+'%') if audio['available'] else 'No output device')
            self.power_title.set_label('Battery · '+battery['label'] if show_battery else 'Power mode')
            self.power_detail.set_visible(show_battery)
            self.power_detail.set_label(battery['detail'])
            profiles = self.services.profiles()
            if profiles != self.profile_names:
                self.profile_names = profiles
                titles = {'power-saver':'Power Saver','balanced':'Balanced','performance':'Performance'}
                self.profile.set_model(Gtk.StringList.new([titles[p] for p in profiles]))
            current = value(self.services.power,'ActiveProfile','')
            self.profile.set_visible(bool(profiles))
            self.profile.set_sensitive(bool(profiles) and not self.services.power_busy)
            if not self.services.power_busy:
                self.profile.set_selected(profiles.index(current) if current in profiles else Gtk.INVALID_LIST_POSITION)
            self.error.set_label(self.services.error[:300])
            self.error.set_visible(bool(self.services.error))
        finally:
            self.syncing = False

    def change_wifi(self, _switch, state):
        if not self.syncing:
            self.services.set_wifi(state)
        return True

    def change_volume(self, *_):
        if self.syncing:
            return
        if self.volume_timer:
            GLib.source_remove(self.volume_timer)
        def apply():
            self.volume_timer = 0
            self.services.set_volume(self.volume.get_value())
            return False
        self.volume_timer = GLib.timeout_add(80,apply)

    def change_profile(self, *_):
        index = self.profile.get_selected()
        if not self.syncing and not self.services.power_busy and index < len(self.profile_names):
            self.services.set_profile(self.profile_names[index])

    def close(self):
        self.brightness.close()
        if self.volume_timer:
            GLib.source_remove(self.volume_timer)
            self.volume_timer = 0
