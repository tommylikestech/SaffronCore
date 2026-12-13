"""Internal display brightness. Only logind can authorize a hardware write."""
import os
from pathlib import Path
from threading import Thread

from gi.repository import Gio, GLib, Gtk

BACKLIGHT = Path('/sys/class/backlight')
LOGIN = 'org.freedesktop.login1'


def panel(root=BACKLIGHT):
    """Prefer the GPU backlight over duplicate platform/ACPI interfaces."""
    devices = []
    for item in root.glob('*'):
        try:
            maximum = int((item/'max_brightness').read_text())
            current = int((item/'brightness').read_text())
            if not 0 <= current <= maximum or not 0 < maximum <= 0xffffffff:
                continue
            kind = (item/'type').read_text().strip()
            rank = {'raw': 0, 'platform': 1, 'firmware': 2}.get(kind, 3)
            devices.append((rank, -maximum, item.name, current))
        except (ValueError, OSError):
            continue
    if devices:
        _, negative, name, value = min(devices)
        return name, -negative, value


def level(maximum, percent):
    # Never black out the panel with an accidental drag to the left edge.
    return min(maximum, max(1, round(maximum * percent / 100)))


def set_level(name, value):
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
    # Home can run as a systemd user service, outside the seat's session cgroup.
    display = bus.call_sync(LOGIN, '/org/freedesktop/login1/user/_' + str(os.getuid()),
        'org.freedesktop.DBus.Properties', 'Get', GLib.Variant('(ss)', (LOGIN+'.User', 'Display')),
        GLib.VariantType.new('(v)'), Gio.DBusCallFlags.NONE, 2000, None)
    session, path = display.unpack()[0]
    if not session:
        raise RuntimeError('No graphical session')
    bus.call_sync(LOGIN, path, LOGIN+'.Session', 'SetBrightness',
        GLib.Variant('(ssu)', ('backlight', name, value)), GLib.VariantType.new('()'),
        Gio.DBusCallFlags.NONE, 2000, None)


class Brightness(Gtk.Box):
    def __init__(self):
        super().__init__(spacing=12)
        self.request = self.device = None
        self.busy = self.syncing = self.closed = False
        self.timer = self.watch = 0
        self.append(Gtk.Image(icon_name='display-brightness-symbolic', tooltip_text='Screen brightness'))
        self.scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1, 100, 1)
        self.scale.set_hexpand(True)
        self.scale.set_draw_value(False)
        self.scale.update_property([Gtk.AccessibleProperty.LABEL], ['Screen brightness'])
        self.scale.connect('value-changed', self.change)
        self.append(self.scale)
        self.percent = Gtk.Label(width_chars=5)
        self.append(self.percent)
        self.connect('map', self.mapped)
        self.connect('unmap', self.unmapped)
        self.refresh()

    def mapped(self, *_):
        self.refresh()
        if self.get_mapped() and not self.watch and not self.closed:
            # sysfs does not guarantee change notifications for firmware hotkeys.
            self.watch = GLib.timeout_add_seconds(1, self.refresh)

    def unmapped(self, *_):
        if self.watch:
            GLib.source_remove(self.watch)
            self.watch = 0

    def refresh(self):
        if self.closed:
            return False
        if not self.busy and self.request is None:
            self.device = panel()
            self.set_visible(bool(self.device))
            if self.device:
                _, maximum, value = self.device
                self.syncing = True
                percent = max(1, round(value * 100 / maximum))
                self.scale.set_value(percent)
                self.percent.set_text(str(percent)+'%')
                self.syncing = False
        return True

    def step(self, delta):
        self.refresh()
        if self.device:
            self.scale.set_value(self.scale.get_value() + delta)

    def change(self, *_):
        if self.closed or self.syncing or not self.device:
            return
        name, maximum, _ = self.device
        percent = round(self.scale.get_value())
        self.percent.set_text(str(percent)+'%')
        self.request = (name, level(maximum, percent))
        if not self.busy and not self.timer:
            self.timer = GLib.timeout_add(45, self.apply)

    def apply(self):
        self.timer = 0
        if self.closed or not self.request:
            return False
        target, self.request = self.request, None
        self.busy = True

        def send():
            try:
                set_level(*target)
                GLib.idle_add(self.done, True)
            except (GLib.Error, RuntimeError):
                GLib.idle_add(self.done, False)

        Thread(target=send, daemon=True).start()
        return False

    def done(self, success):
        self.busy = False
        if self.closed:
            return
        self.scale.set_tooltip_text(None if success else 'Could not adjust this panel. Check your active session and backlight driver.')
        if success:
            self.scale.remove_css_class('error')
        else:
            self.scale.add_css_class('error')
        if self.request:
            self.apply()
        elif not success:
            self.refresh()
            self.percent.set_text('Error')

    def close(self):
        self.closed = True
        self.unmapped()
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
