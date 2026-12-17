#!/usr/bin/python3
"""SaffronCore native desktop surfaces. GPL-3.0-or-later, 2026.

The compositor owns windows, gestures and locking. This unprivileged GTK client
owns wallpaper, the Shelf and App Library. Existing SaffronCore apps stay intact.
"""
from ctypes import CDLL
CDLL('libgtk4-layer-shell.so.0')  # Must precede GTK's libwayland-client loading.
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('Gtk4LayerShell', '1.0')
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import Adw, Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango
from gi.repository import Gtk4LayerShell as Layer
from datetime import datetime
import logging
import os
import re
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from desktop_settings import pinned_settings
from ipc import Compositor
from services import Services
from control_center import ControlCenter
from spaces import Spaces
from app_info import lookup as lookup_app, launch as launch_app
from wallpaper import WallpaperLoader
from productivity import Productivity
from productivity_view import ProductivityView
from focus import Focus
from artwork import Artwork
from shell_api import ShellAPI
from clock_watch import TimezoneWatch
from login_updates import LoginUpdates
from shelf_pins import ShelfDrag, context_menu

BASE = Path(__file__).resolve().parent
def command(argv):
    try:
        Gio.Subprocess.new(argv, Gio.SubprocessFlags.NONE)
    except GLib.Error:
        logging.exception('Could not launch %s', argv[0])

def image(icon, size):
    widget = Gtk.Image.new_from_gicon(icon) if icon else Gtk.Image.new_from_icon_name('application-x-executable')
    widget.set_pixel_size(size)
    return widget

def button(icon, label, callback, size=20):
    widget = Gtk.Button()
    widget.set_child(image(Gio.ThemedIcon.new(icon), size))
    widget.set_tooltip_text(label)
    widget.update_property([Gtk.AccessibleProperty.LABEL], [label])
    widget.connect('clicked', lambda *_: callback())
    return widget

def clear(box):
    while box.get_first_child():
        box.remove(box.get_first_child())

class Desktop(Adw.Application):
    def __init__(self):
        super().__init__(application_id='org.saffroncore.NativeShell',
                         flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.surfaces = []
        self.shelves = []
        self.clocks = []
        self.library = None
        self.cached_library = None
        self.library_timer = 0
        self.refresh_timer = 0
        self.views = []
        self.view_signature = None
        self.ready = False
        self.clock_timer = 0
        self.timezone_watch = None
        self.compositor = None
        self.services = None
        self.controls = []
        self.power_dialog = None
        self.power_request = None
        self.monitor_connections = []
        self.monitor_timer = 0
        self.spaces = Spaces(self)
        self.wallpapers = WallpaperLoader()
        self.productivity = self.focus = self.artwork = self.shell_api = None
        self.productivity_views = []
        self.productivity_selection = 0

    def do_command_line(self, line):
        self.activate()
        if '--library' in line.get_arguments():
            self.toggle_library()
        if '--spaces' in line.get_arguments():
            self.spaces.toggle()
        if '--productivity' in line.get_arguments():
            self.toggle_productivity()
        if '--controls' in line.get_arguments():
            self.productivity.unlocked(lambda: self.show_controls(True))
        for option, executable in (('--home','saffroncore-welcome'), ('--notes','saffroncore-notes'), ('--ask','ask-saffroncore')):
            if option in line.get_arguments():
                self.hide_library()
                self.spaces.hide()
                command([executable])
        return 0

    def do_activate(self):
        if self.ready:
            return
        self.ready = True
        self.hold()
        self.interface = Gio.Settings.new('org.gnome.desktop.interface')
        self.calendar_settings = Gio.Settings.new('org.gnome.desktop.calendar')
        self.preferences = Gio.Settings.new('org.gnome.shell.extensions.saffroncore')
        self.favorites = pinned_settings(native=True)
        self.background = Gio.Settings.new('org.gnome.desktop.background')
        self.gtk_settings = Gtk.Settings.get_default()
        self.interface.connect('changed', self.interface_changed)
        self.interface_changed()
        self.preferences.connect('changed', self.preference_changed)
        self.favorites.connect('changed::favorite-apps', lambda *_: self.render_shelves())
        self.background.connect('changed', lambda *_: self.render_backgrounds())
        provider = Gtk.CssProvider()
        provider.load_from_path(str(BASE/'shell.css'))
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), provider,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.monitors = Gdk.Display.get_default().get_monitors()
        self.monitors.connect('items-changed', self.queue_monitors)
        self.app_monitor = Gio.AppInfoMonitor.get()
        self.app_monitor.connect('changed', self.apps_changed)
        self.apps_changed()
        self.compositor = Compositor(self.schedule_views, self.quit)
        self.services = Services(self.hardware_changed)
        self.productivity = Productivity(self.get_dbus_connection(),self.compositor,self.productivity_changed)
        self.artwork = Artwork(self.productivity_changed)
        self.focus = Focus(self.preferences,self.productivity_changed,self.get_dbus_connection())
        self.shell_api = ShellAPI(self.get_dbus_connection(),self.productivity.unlocked,{
            'OpenCompass':lambda:command(['ask-saffroncore']),
            'OpenLibrary':self.toggle_library,
            'BrightnessUp':lambda: self.controls and self.controls[0].brightness.step(5),
            'BrightnessDown':lambda: self.controls and self.controls[0].brightness.step(-5),
            'OpenControlCenter':self.show_controls,
            'ToggleFocus':self.focus.toggle})
        self.build_monitors()
        self.schedule_views()
        self.timezone_watch = TimezoneWatch(self.update_clock)
        self.clock_timer = GLib.timeout_add_seconds(15, self.update_clock)
        self.login_updates = LoginUpdates(self, self.productivity.unlocked, command)

    def interface_changed(self, *_):
        theme = self.interface.get_string('cursor-theme')
        size = self.interface.get_int('cursor-size')
        if getattr(self, '_cursor', None) != (theme, size):
            self._cursor = (theme, size)
            self.gtk_settings.set_property('gtk-cursor-theme-name', theme)
            self.gtk_settings.set_property('gtk-cursor-theme-size', size)
            # Both shell launches and bus-activated applications need the
            # updated session environment. Keep XWayland resources in sync.
            os.environ.update(XCURSOR_THEME=theme, XCURSOR_SIZE=str(size))
            try:
                Gio.Subprocess.new(['/usr/bin/dbus-update-activation-environment', '--systemd',
                                    'XCURSOR_THEME', 'XCURSOR_SIZE'], Gio.SubprocessFlags.NONE)
                if (os.environ.get('DISPLAY') and os.access('/usr/bin/xrdb', os.X_OK)
                        and re.fullmatch(r'[\w .+-]{1,160}', theme)):
                    xrdb = Gio.Subprocess.new(['/usr/bin/xrdb', '-merge', '-nocpp'],
                                              Gio.SubprocessFlags.STDIN_PIPE)
                    xrdb.communicate_utf8_async(f'Xcursor.theme: {theme}\nXcursor.size: {size}\n',
                                                None, self.cursor_resources)
            except GLib.Error as exc:
                logging.warning('Cursor sync failed: %s', exc)
        self.gtk_settings.set_property('gtk-icon-theme-name', self.interface.get_string('icon-theme'))
        self.gtk_settings.set_property('gtk-font-name', self.interface.get_string('font-name'))
        self.gtk_settings.set_property('gtk-enable-animations', self.interface.get_boolean('enable-animations'))
        self.update_clock()
        if self.cached_library:
            self.discard_library()
        for control in self.controls:
            control.update()
        if self.surfaces:
            self.render_backgrounds()
            self.layout_productivity()

    @staticmethod
    def cursor_resources(process, result):
        try:
            process.communicate_utf8_finish(result)
            if not process.get_successful():
                logging.warning('XWayland did not accept cursor preferences')
        except GLib.Error as exc:
            logging.warning('XWayland cursor sync failed: %s', exc)

    def preference_changed(self, _settings, key):
        if key.startswith('taskbar-'):
            self.render_shelves()
        elif key in ('show-desktop-cards', 'widget-position') or key.endswith('-widget'):
            self.refresh_widgets()
        elif key.startswith('productivity-') or key == 'show-productivity-bar':
            self.productivity_changed()
            self.layout_productivity()

    def surface(self, monitor, kind, layer, anchors, keyboard=Layer.KeyboardMode.NONE):
        window = Gtk.ApplicationWindow(application=self, title='SaffronCore '+kind)
        window.add_css_class('native-surface')
        Layer.init_for_window(window)
        Layer.set_namespace(window, 'saffroncore-'+kind)
        Layer.set_monitor(window, monitor)
        Layer.set_layer(window, layer)
        Layer.set_keyboard_mode(window, keyboard)
        for anchor in anchors:
            Layer.set_anchor(window, anchor, True)
        return window

    def queue_monitors(self, *_):
        if not self.monitor_timer:
            self.monitor_timer = GLib.timeout_add(100, self.build_monitors)

    def build_monitors(self):
        self.monitor_timer = 0
        self.wallpapers.cancel_all()
        for monitor, connection in self.monitor_connections:
            monitor.disconnect(connection)
        self.monitor_connections = []
        self.hide_library()
        self.discard_library()
        self.spaces.hide()
        for bar in self.productivity_views:
            bar.close()
        self.productivity_views = []
        for control in self.controls:
            control.close()
        self.controls = []
        for surface in self.surfaces:
            surface['window'].destroy()
        self.surfaces, self.shelves, self.clocks = [], [], []
        for monitor in self.monitors:
            self.monitor_connections.append((monitor, monitor.connect('notify::geometry', self.queue_monitors)))
            rect = monitor.get_geometry()
            if rect.width <= 0 or rect.height <= 0:
                continue
            window = self.surface(monitor, 'background', Layer.Layer.BACKGROUND,
                                 [Layer.Edge.TOP, Layer.Edge.BOTTOM, Layer.Edge.LEFT, Layer.Edge.RIGHT])
            picture = Gtk.Picture()
            picture.set_content_fit(Gtk.ContentFit.COVER)
            overlay = Gtk.Overlay()
            overlay.set_child(picture)
            widgets = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10,
                              valign=Gtk.Align.START, margin_top=64, margin_start=24, margin_end=24)
            overlay.add_overlay(widgets)
            window.set_child(overlay)
            self.surfaces.append({'kind':'background', 'window':window, 'picture':picture,
                                  'monitor':monitor, 'widgets':widgets})
            window.present()
            self.make_shelf(monitor)
            self.productivity_views.append(ProductivityView(self,monitor))
        self.render_backgrounds()
        self.render_shelves()
        self.refresh_widgets()
        return GLib.SOURCE_REMOVE

    def refresh_widgets(self):
        for surface in self.surfaces:
            if surface['kind'] != 'background':
                continue
            group = surface['widgets']
            clear(group)
            surface['cards'] = {}
            rect = surface['monitor'].get_geometry()
            if not self.preferences.get_boolean('show-desktop-cards') or rect.width < 960 or rect.height < 650:
                continue
            left = self.preferences.get_string('widget-position') == 'left'
            group.set_halign(Gtk.Align.START if left else Gtk.Align.END)
            for name, icon, activate in (
                    ('clock','preferences-system-time-symbolic',lambda:command(
                        ['/usr/bin/python3','-I','/usr/share/saffroncore/clock.py'])),
                    ('calendar','x-office-calendar-symbolic',lambda:command(
                        ['orage'] if os.access('/usr/bin/orage',os.X_OK) else
                        ['/usr/bin/python3','-I','/usr/share/saffroncore/clock.py','--calendar'])),
                    ('focus','saffroncore-focus-symbolic',lambda:self.productivity.unlocked(self.focus.toggle))):
                key = 'show-'+name+'-widget'
                if not self.preferences.get_boolean(key):
                    continue
                row = Gtk.Box(spacing=6, css_classes=['desktop-card'])
                content = Gtk.Box(spacing=12)
                content.append(Gtk.Image(icon_name=icon, pixel_size=22))
                title = Gtk.Label(xalign=0, hexpand=True, css_classes=['control-title'])
                content.append(title)
                tile = Gtk.Button(child=content, hexpand=True, tooltip_text='Open '+name if name!='focus' else 'Toggle Focus')
                tile.connect('clicked', lambda _button, action=activate: action())
                row.append(tile)
                row.append(button('window-close-symbolic','Remove '+name,
                                  lambda setting=key:self.preferences.set_boolean(setting,False),14))
                row.set_size_request(236,-1)
                group.append(row)
                surface['cards'][name] = title
        self.update_clock()

    def hardware_changed(self):
        for control in self.controls:
            control.update()

    def render_backgrounds(self):
        dark = self.interface.get_string('color-scheme') == 'prefer-dark'
        uri = self.background.get_string('picture-uri-dark' if dark else 'picture-uri')
        path = Gio.File.new_for_uri(uri).get_path() if uri else None
        if not path:
            path = '/usr/share/backgrounds/saffroncore/orbit.svg'
        for surface in self.surfaces:
            if surface['kind'] != 'background':
                continue
            rect = surface['monitor'].get_geometry()
            if rect.width <= 0 or rect.height <= 0:
                continue
            scale = surface['monitor'].get_scale_factor()
            width, height = rect.width * scale, rect.height * scale
            key = (path, width, height)
            if surface.get('wallpaper_key') == key:
                continue
            surface['wallpaper_key'] = key
            def ready(pixbuf, item=surface, dimensions=(width,height)):
                if pixbuf is not None:
                    item['picture'].set_paintable(Gdk.Texture.new_for_pixbuf(pixbuf))
                else:
                    # Keep the current image when a new selection cannot decode.
                    item.pop('wallpaper_key', None)
                    logging.warning('Selected wallpaper could not be decoded')
                    if item['picture'].get_paintable() is None:
                        def fallback(image):
                            if image is not None:
                                item['picture'].set_paintable(Gdk.Texture.new_for_pixbuf(image))
                        self.wallpapers.load(item['picture'],
                            '/usr/share/backgrounds/saffroncore/orbit.svg',
                            *dimensions, fallback)
            self.wallpapers.load(surface['picture'], path, width, height, ready)

    def make_shelf(self, monitor):
        window = self.surface(monitor, 'shelf', Layer.Layer.TOP,
                              [Layer.Edge.BOTTOM, Layer.Edge.LEFT, Layer.Edge.RIGHT], Layer.KeyboardMode.ON_DEMAND)
        Layer.auto_exclusive_zone_enable(window)
        box = Gtk.CenterBox()
        box.add_css_class('native-shelf')
        start = Gtk.Box(spacing=4)
        start.append(button('saffroncore', 'SaffronCore Home', lambda: command(['saffroncore-welcome'])))
        search = button('system-search-symbolic', 'Ask SaffronCore · Super K', lambda: command(['ask-saffroncore']))
        start.append(search)
        start.append(button('view-dual-symbolic','Spaces · Super E',self.spaces.toggle))
        box.set_start_widget(start)
        apps = Gtk.Box(spacing=2)
        ShelfDrag(apps, self.favorites)
        box.set_center_widget(apps)
        end = Gtk.Box(spacing=2)
        clock = Gtk.MenuButton()
        calendar = Gtk.Popover()
        calendar_view = Gtk.Calendar(css_classes=['calendar'])
        self.calendar_settings.bind('show-weekdate', calendar_view,
            'show-week-numbers', Gio.SettingsBindFlags.GET)
        calendar.set_child(calendar_view)
        clock.set_popover(calendar)
        self.clocks.append(clock)
        end.append(clock)
        control = ControlCenter(self.services, lambda: command(['saffroncore-welcome']),
            lambda: command(['saffroncore-native-lock']), self.confirm_logout, self.interface,
            network_settings=lambda: command(['saffroncore-welcome', '--device-panel',
                'wifi' if self.services.network()['wifi'] else 'network']),
            power_action=self.confirm_power)
        self.controls.append(control)
        end.append(control.button)
        session = Gtk.MenuButton(icon_name='system-shutdown-symbolic', tooltip_text='Power and session')
        session.update_property([Gtk.AccessibleProperty.LABEL], ['Power and session'])
        menu = Gtk.Popover()
        controls = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        controls.append(Gtk.Label(label='SaffronCore 2.2 · Beta 2', css_classes=['caption']))
        lock = Gtk.Button(label='Lock · Super L')
        lock.connect('clicked', lambda *_: (menu.popdown(), command(['saffroncore-native-lock'])))
        controls.append(lock)
        logout = Gtk.Button(label='Log Out…')
        logout.connect('clicked', lambda *_: (menu.popdown(), self.confirm_logout()))
        controls.append(logout)
        controls.append(Gtk.Separator())
        for action, label in (('reboot', 'Restart…'), ('poweroff', 'Shut Down…')):
            item = Gtk.Button(label=label)
            item.connect('clicked', lambda _, choice=action: (menu.popdown(), self.confirm_power(choice)))
            controls.append(item)
        menu.set_child(controls)
        session.set_popover(menu)
        end.append(session)
        box.set_end_widget(end)
        window.set_child(box)
        self.shelves.append((box, apps, start, search, monitor))
        self.surfaces.append({'kind':'shelf','window':window})
        window.present()

    def productivity_changed(self):
        if self.focus and self.artwork:
            for surface in self.surfaces:
                if 'focus' in surface.get('cards',{}):
                    surface['cards']['focus'].set_label(self.focus.text)
            for bar in self.productivity_views:
                bar.render()

    def layout_productivity(self):
        for bar in self.productivity_views:
            bar.layout()

    def cycle_productivity(self):
        self.productivity_selection += 1
        self.productivity_changed()

    def toggle_productivity(self):
        def reveal():
            self.hide_library()
            self.spaces.hide()
            if self.productivity_views:
                bar = self.productivity_views[0]
                bar.hide() if bar.expanded else bar.show(True)
        self.productivity.unlocked(reveal)

    def show_controls(self, toggle=False):
        self.hide_library()
        self.spaces.hide()
        for bar in self.productivity_views:
            bar.hide()
        if self.controls:
            control = self.controls[0]
            if toggle and control.popover.get_visible():
                control.button.popdown()
            else:
                control.button.grab_focus()
                control.button.popup()

    def update_clock(self):
        twelve_hour = self.interface.get_string('clock-format') == '12h'
        moment = datetime.now()
        now = moment.strftime('%I:%M %p' if twelve_hour else '%H:%M')
        if twelve_hour:
            now = now.lstrip('0')
        prefix = []
        if self.interface.get_boolean('clock-show-weekday'):
            prefix.append(moment.strftime('%a'))
        if self.interface.get_boolean('clock-show-date'):
            prefix.append(moment.strftime('%b %d').replace(' 0', ' '))
        text = ' · '.join((*prefix, now))
        for surface in self.surfaces:
            cards = surface.get('cards',{})
            if 'clock' in cards:
                cards['clock'].set_label(moment.strftime('%A')+' · '+now)
            if 'calendar' in cards:
                cards['calendar'].set_label(moment.strftime('%B %d, %Y'))
            if 'focus' in cards:
                cards['focus'].set_label(self.focus.text)
        for widget in self.clocks:
            widget.set_label(text)
        return True

    def discard_library(self):
        if self.cached_library:
            self.cached_library.destroy()
            self.cached_library = None

    def apps_changed(self, *_):
        self.discard_library()
        self.apps = sorted([a for a in Gio.AppInfo.get_all() if a.should_show()],
                           key=lambda a: a.get_display_name().casefold())
        if self.shelves:
            self.render_shelves()
        if self.library:
            self.render_library()

    def launch(self, app):
        self.hide_library()
        app_id = app.get_id().removesuffix('.desktop')
        matching = [v for v in self.views if v.get('app-id', '').casefold() == app_id.casefold()]
        if matching:
            self.compositor.call('window-rules/focus-view', {'id': matching[-1]['id']})
        else:
            try:
                launch_app(app, Gdk.Display.get_default().get_app_launch_context())
            except (GLib.Error, OSError, ValueError):
                logging.exception('Application launch failed: %s', app.get_id())

    def render_shelves(self):
        favorites = self.favorites.get_strv('favorite-apps')
        pins = [lookup_app(name) for name in favorites]
        pins = [app for app in pins if app]
        known = {app.get_id().removesuffix('.desktop').casefold() for app in pins}
        for view in self.views:
            name = view.get('app-id', '')
            if name.casefold() not in known:
                app = lookup_app(name)
                if app:
                    pins.append(app)
                    known.add(name.casefold())
        running = {v.get('app-id', '').casefold() for v in self.views}
        active = {v.get('app-id', '').casefold() for v in self.views if v.get('activated')}
        size = self.preferences.get_int('taskbar-icon-size')
        for shelf, box, start, search, monitor in self.shelves:
            clear(box)
            if self.preferences.get_boolean('taskbar-search-label'):
                search.set_label('Ask SaffronCore')
            else:
                search.set_icon_name('system-search-symbolic')
            left = self.preferences.get_string('taskbar-alignment') == 'left'
            if left and box.get_parent() == shelf:
                shelf.set_center_widget(None)
                start.append(box)
            elif not left and box.get_parent() == start:
                start.remove(box)
                shelf.set_center_widget(box)
            # Keep system controls reachable even with a long list of pins.
            reserved = 610 if self.preferences.get_boolean('taskbar-search-label') else 520
            capacity = max(1, min(24,(monitor.get_geometry().width-reserved)//(size+20)-1))
            (shelf.remove_css_class if self.preferences.get_boolean('taskbar-translucent') else shelf.add_css_class)('opaque')
            box.append(button('saffroncore-library', 'Your apps · Super A', self.toggle_library, size))
            for app in pins[:capacity]:
                tile = Gtk.Button(child=image(app.get_icon(), size), tooltip_text=app.get_display_name())
                tile.shelf_id = app.get_id()
                context_menu(tile, tile.shelf_id, self.favorites)
                tile.connect('clicked', lambda _b, item=app: self.launch(item))
                name = app.get_id().removesuffix('.desktop').casefold()
                if name in running:
                    tile.add_css_class('running')
                if name in active:
                    tile.add_css_class('active')
                box.append(tile)
            unknown = [v for v in self.views if not lookup_app(v.get('app-id',''))]
            for view in unknown[:max(0,capacity-len(pins))]:
                tile = button('application-x-executable',view.get('title') or 'Window',
                    lambda v=view:self.compositor.call('window-rules/focus-view',{'id':v['id']}),size)
                tile.add_css_class('running')
                box.append(tile)

    def schedule_views(self):
        if not self.refresh_timer:
            self.refresh_timer = GLib.timeout_add(60, self.refresh_views)

    def refresh_views(self):
        self.refresh_timer = 0
        def received(views):
            self.views = [v for v in views if v.get('role') == 'toplevel' and v.get('mapped')]
            self.spaces.refresh()
            self.layout_productivity()
            signature = tuple((v['id'], v.get('app-id'), v.get('activated')) for v in self.views)
            if signature != self.view_signature:
                self.view_signature = signature
                self.render_shelves()
        self.compositor.call('window-rules/list-views', done=received)
        return False

    def toggle_library(self):
        self.spaces.hide()
        if self.library:
            self.hide_library()
            return
        monitor = self.monitors.get_item(0)
        if not monitor:
            return
        if self.cached_library:
            self.library, self.cached_library = self.cached_library, None
            for bar in self.productivity_views:
                bar.hide()
            self.carousel.scroll_to(self.carousel.get_nth_page(0), False)
            self.library.present()
            self.search.grab_focus()
            return
        window = self.surface(monitor, 'library', Layer.Layer.OVERLAY,
            [Layer.Edge.TOP, Layer.Edge.BOTTOM, Layer.Edge.LEFT, Layer.Edge.RIGHT], Layer.KeyboardMode.EXCLUSIVE)
        self.library = window
        for bar in self.productivity_views:
            bar.hide()
        overlay = Gtk.Overlay()
        away = Gtk.Button(css_classes=['library-backdrop'])
        away.connect('clicked', lambda *_: self.hide_library())
        overlay.set_child(away)
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18,
                       halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, css_classes=['library-card'])
        rect = monitor.get_geometry()
        self.library_columns = max(3, min(6, (rect.width-100)//130))
        self.library_rows = max(2, min(4, (rect.height-240)//115))
        card.set_size_request(self.library_columns*130, -1)
        title = Gtk.Box()
        title.append(Gtk.Label(label='Your apps', hexpand=True, xalign=0, css_classes=['title']))
        title.append(button('window-close-symbolic', 'Close app library', self.hide_library))
        card.append(title)
        self.search = Gtk.SearchEntry(placeholder_text='Search your apps')
        self.search.connect('search-changed', lambda *_: self.queue_library())
        card.append(self.search)
        self.carousel = Adw.Carousel(allow_mouse_drag=True, allow_scroll_wheel=True,
                                    allow_long_swipes=True)
        card.append(self.carousel)
        navigation = Gtk.Box(spacing=16, halign=Gtk.Align.CENTER)
        navigation.append(button('go-previous-symbolic', 'Previous page', lambda: self.library_page(-1)))
        self.indicator = Adw.CarouselIndicatorDots(carousel=self.carousel)
        navigation.append(self.indicator)
        navigation.append(button('go-next-symbolic', 'Next page', lambda: self.library_page(1)))
        card.append(navigation)
        overlay.add_overlay(card)
        window.set_child(overlay)
        keys = Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keys.connect('key-pressed', self.library_key)
        window.add_controller(keys)
        self.render_library()
        window.present()
        self.search.grab_focus()

    def queue_library(self):
        if not self.library:
            return
        if self.library_timer:
            GLib.source_remove(self.library_timer)
        self.library_timer = GLib.timeout_add(100, self.render_library)

    def render_library(self):
        self.library_timer = 0
        if not self.library:
            return False
        while self.carousel.get_n_pages():
            self.carousel.remove(self.carousel.get_nth_page(0))
        words = self.search.get_text().casefold().split()
        self.library_filtered = bool(words)
        apps = [a for a in self.apps if all(w in (a.get_display_name()+' '+(a.get_description() or '')).casefold() for w in words)]
        count = self.library_columns*self.library_rows
        for offset in range(0, max(1,len(apps)), count):
            grid = Gtk.Grid(column_spacing=4, row_spacing=4)
            grid.set_size_request(self.library_columns*130, self.library_rows*115)
            if not apps:
                grid.attach(Gtk.Label(label='No matching apps', css_classes=['caption']),0,0,self.library_columns,1)
            for index, app in enumerate(apps[offset:offset+count]):
                tile = Gtk.Button(css_classes=['app-tile'])
                content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
                content.append(image(app.get_icon(), 48))
                content.append(Gtk.Label(label=app.get_display_name(), max_width_chars=15,
                                          ellipsize=Pango.EllipsizeMode.END))
                tile.set_child(content)
                tile.set_size_request(126, 110)
                tile.set_tooltip_text(app.get_display_name())
                context_menu(tile, app.get_id(), self.favorites)
                tile.connect('clicked', lambda _b, item=app: self.launch(item))
                grid.attach(tile, index%self.library_columns, index//self.library_columns,1,1)
            self.carousel.append(grid)
        return False

    def library_page(self, direction):
        if self.library:
            index = max(0,min(self.carousel.get_n_pages()-1, round(self.carousel.get_position())+direction))
            self.carousel.scroll_to(self.carousel.get_nth_page(index), self.interface.get_boolean('enable-animations'))

    def library_key(self, _controller, key, _code, _state):
        if key == Gdk.KEY_Escape:
            self.hide_library()
        elif key == Gdk.KEY_Page_Down:
            self.library_page(1)
        elif key == Gdk.KEY_Page_Up:
            self.library_page(-1)
        else:
            return False
        return True

    def hide_library(self):
        if self.library_timer:
            GLib.source_remove(self.library_timer)
            self.library_timer = 0
        if self.library:
            # Keep one unfiltered grid for repeat opens. Never cache searches.
            if self.search.get_text() or self.library_filtered:
                self.library.destroy()
            else:
                self.library.set_visible(False)
                self.cached_library = self.library
            self.library = None
            self.layout_productivity()

    def confirm_power(self, action):
        labels = {'reboot': 'Restart', 'poweroff': 'Shut Down'}
        if action not in labels or self.power_request:
            return
        if self.power_dialog:
            self.power_dialog.present(None)
            return
        body = 'Save your work first. All open applications will close.'
        if any(os.path.lexists(p) for p in ('/system-update', '/etc/system-update')):
            body += ' A prepared system update will run at the next startup.'
        dialog = Adw.AlertDialog(heading='Restart this computer?' if action == 'reboot'
                                  else 'Shut down this computer?', body=body)
        dialog.add_response('cancel', 'Cancel')
        dialog.add_response(action, labels[action])
        dialog.set_default_response('cancel')
        dialog.set_close_response('cancel')
        dialog.set_response_appearance(action, Adw.ResponseAppearance.DESTRUCTIVE)
        self.power_dialog = dialog

        def failed(message):
            self.power_request = None
            error = Adw.AlertDialog(heading=labels[action] + ' was blocked',
                body=message[:480] or 'Close any apps preventing this action and try again.')
            error.add_response('close', 'Close')
            error.present(None)

        def finished(process, result):
            try:
                _, _, detail = process.communicate_utf8_finish(result)
                if not process.get_successful():
                    failed((detail or '').strip())
                    return
            except GLib.Error as exc:
                failed(exc.message)
                return
            self.power_request = None

        def respond(_dialog, response):
            self.power_dialog = None
            if response != action or self.power_request:
                return
            try:
                # Run as the desktop user. Respect logind policy and app inhibitors.
                self.power_request = Gio.Subprocess.new(
                    ['/usr/bin/systemctl', '--check-inhibitors=yes', action],
                    Gio.SubprocessFlags.STDERR_PIPE)
                self.power_request.communicate_utf8_async(None, None, finished)
            except GLib.Error as exc:
                failed(exc.message)

        dialog.connect('response', respond)
        dialog.present(None)

    def confirm_logout(self):
        dialog = Adw.AlertDialog(heading='Log out of SaffronCore?',
            body='Save your work first. Logging out will close your applications.')
        dialog.add_response('cancel', 'Cancel')
        dialog.add_response('logout', 'Log Out')
        dialog.set_default_response('cancel')
        dialog.set_close_response('cancel')
        dialog.set_response_appearance('logout', Adw.ResponseAppearance.DESTRUCTIVE)
        def response(_dialog, result):
            if result == 'logout':
                # Let the session supervisor stop its compositor and agents.
                # Killing the whole logind scope can also interrupt GDM's PAM
                # worker while it is handing the virtual terminal back.
                self.quit()
        dialog.connect('response', response)
        dialog.present(self.surfaces[0]['window'])

    def do_shutdown(self):
        if getattr(self, 'login_updates', None):
            self.login_updates.close()
        self.wallpapers.close()
        if self.timezone_watch:self.timezone_watch.close();self.timezone_watch=None
        if self.ready:
            self.hide_library()
            self.discard_library()
            self.spaces.hide()
            for bar in self.productivity_views:
                bar.close()
            self.productivity_views = []
            for service in (self.shell_api,self.productivity,self.focus,self.artwork):
                if service:
                    service.close()
            for timer in (self.clock_timer, self.refresh_timer, self.monitor_timer):
                if timer:
                    GLib.source_remove(timer)
            for monitor, connection in self.monitor_connections:
                monitor.disconnect(connection)
            self.monitor_connections = []
            if self.compositor:
                self.compositor.close()
            for control in self.controls:
                control.close()
            if self.services:
                self.services.close()
        Adw.Application.do_shutdown(self)

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    sys.exit(Desktop().run(sys.argv))
