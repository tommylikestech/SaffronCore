"""Home pointer controls; shared saved preferences, native libinput application.

Original SaffronCore code, GPL-3.0-or-later, 2026. No input access outside the
visible test area, privileged helper, periodic hardware polling or extra daemon.
"""
from concurrent.futures import ThreadPoolExecutor
from gi.repository import Adw, Gio, GLib, Gtk
from ipc import request


class PointerDialog(Adw.Dialog):
    def __init__(self):
        super().__init__(title='Mouse & touchpad', content_width=600, content_height=650)
        self.add_css_class('native-device-settings')
        self.closed = self.updating = self.pending = self.again = self.available = False
        self.refresh_source = 0
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='pointer-state')
        self.mouse = Gio.Settings.new('org.gnome.desktop.peripherals.mouse')
        self.touchpad = Gio.Settings.new('org.gnome.desktop.peripherals.touchpad')
        self.controls = []
        self.handlers = []
        self.connect('closed', lambda *_: self.cleanup())
        toolbar = Adw.ToolbarView(); self.set_child(toolbar)
        header = Adw.HeaderBar(); toolbar.add_top_bar(header)
        self.refresh_button = Gtk.Button(icon_name='view-refresh-symbolic', tooltip_text='Refresh connected devices')
        self.refresh_button.connect('clicked', lambda *_: self.refresh())
        header.pack_end(self.refresh_button)
        self.error = Adw.Banner(title='', revealed=False); toolbar.add_top_bar(self.error)
        page = Adw.PreferencesPage(); toolbar.set_content(page)
        hardware = Adw.PreferencesGroup(); page.add(hardware)
        self.devices = Adw.ExpanderRow(title='Connected devices', subtitle='Checking hardware', use_markup=False)
        hardware.add(self.devices)
        self.device_rows = []

        mouse = Adw.PreferencesGroup(title='Mouse'); page.add(mouse)
        self.mouse_speed = self.speed(mouse, self.mouse, 'Pointer speed')
        self.mouse_primary = self.choice(mouse, self.mouse, 'left-handed', 'Primary button',
            [('Left', False), ('Right', True)], boolean=True)
        self.mouse_accel = self.choice(mouse, self.mouse, 'accel-profile', 'Pointer acceleration',
            [('Device default', 'default'), ('Adaptive', 'adaptive'), ('Flat', 'flat')])
        self.mouse_natural = self.switch(mouse, self.mouse, 'natural-scroll', 'Natural scrolling',
            'Move content in the same direction as the scroll gesture.')
        self.mouse_middle = self.switch(mouse, self.mouse, 'middle-click-emulation', 'Emulate middle click',
            'Press left and right buttons together on supported mice.')

        touchpad = Adw.PreferencesGroup(title='Touchpad',
            description='Super + I opens Home from the keyboard if the touchpad is turned off.')
        page.add(touchpad)
        self.touchpad_mode = self.choice(touchpad, self.touchpad, 'send-events', 'Touchpad',
            [('On', 'enabled'), ('Off', 'disabled'), ('Off when a mouse is connected', 'disabled-on-external-mouse')])
        self.touchpad_speed = self.speed(touchpad, self.touchpad, 'Pointer speed')
        self.touchpad_primary = self.choice(touchpad, self.touchpad, 'left-handed', 'Primary button',
            [('Same as mouse', 'mouse'), ('Left', 'right'), ('Right', 'left')])
        self.touchpad_accel = self.choice(touchpad, self.touchpad, 'accel-profile', 'Pointer acceleration',
            [('Device default', 'default'), ('Adaptive', 'adaptive'), ('Flat', 'flat')])
        self.touchpad_natural = self.switch(touchpad, self.touchpad, 'natural-scroll', 'Natural scrolling',
            'Move content in the same direction as your fingers.')
        self.touchpad_typing = self.switch(touchpad, self.touchpad, 'disable-while-typing', 'Pause while typing',
            'Reduce accidental pointer movement while using the keyboard.')
        self.scroll = Adw.ComboRow(title='Scrolling method', use_markup=False,
            model=Gtk.StringList.new(['Device default', 'Two fingers', 'Edge', 'Off']))
        touchpad.add(self.scroll)
        self.scroll.connect('notify::selected', self.write_scroll)
        self.touchpad_click = self.choice(touchpad, self.touchpad, 'click-method', 'Click method',
            [('Device default', 'default'), ('Number of fingers', 'fingers'), ('Button areas', 'areas'), ('Off', 'none')])
        self.touchpad_middle = self.switch(touchpad, self.touchpad, 'middle-click-emulation', 'Emulate middle click',
            'Combine the left and right physical buttons on supported touchpads.')
        taps = Adw.PreferencesGroup(title='Tap gestures'); page.add(taps)
        self.tap = self.switch(taps, self.touchpad, 'tap-to-click', 'Tap to click', 'Tap with a finger instead of pressing the touchpad.')
        self.tap_drag = self.switch(taps, self.touchpad, 'tap-and-drag', 'Tap and drag', 'Tap, then touch again and move to drag.')
        self.drag_lock = self.switch(taps, self.touchpad, 'tap-and-drag-lock', 'Drag lock', 'Continue dragging after briefly lifting your finger.')
        self.tap_map = self.choice(taps, self.touchpad, 'tap-button-map', 'Tap button order',
            [('Device default', 'default'), ('Left, right, middle', 'lrm'), ('Left, middle, right', 'lmr')],
            subtitle='Buttons for one-, two- and three-finger taps.')
        test = Adw.PreferencesGroup(title='Try your buttons', description='This area reads only clicks and scrolling inside it.')
        page.add(test)
        area = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, height_request=96,
                       halign=Gtk.Align.FILL, valign=Gtk.Align.CENTER)
        area.add_css_class('card')
        self.test_label = Gtk.Label(label='Click or scroll here', vexpand=True, wrap=True)
        area.append(self.test_label); test.add(area)
        click = Gtk.GestureClick(button=0)
        click.connect('pressed', self.test_click); area.add_controller(click)
        wheel = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.BOTH_AXES)
        wheel.connect('scroll', self.test_scroll); area.add_controller(wheel)
        self.test_click_controller = click
        for settings in (self.mouse, self.touchpad):
            self.handlers.append((settings, settings.connect('changed', self.changed)))
            self.handlers.append((settings, settings.connect('writable-changed', self.render)))
        self.render(); self.refresh()

    def switch(self, group, settings, key, title, subtitle):
        row = Adw.SwitchRow(title=title, subtitle=subtitle, use_markup=False)
        group.add(row)
        self.controls.append((row, settings, key, 'bool', None))
        row.connect('notify::active', self.write, settings, key, 'bool', None)
        return row

    def speed(self, group, settings, title):
        row = Adw.SpinRow.new_with_range(-1, 1, .05)
        row.set_digits(2); row.set_title(title); row.set_subtitle('−1 is slowest; 1 is fastest.')
        group.add(row)
        self.controls.append((row, settings, 'speed', 'double', None))
        row.connect('notify::value', self.write, settings, 'speed', 'double', None)
        return row

    def choice(self, group, settings, key, title, options, *, boolean=False, subtitle=''):
        row = Adw.ComboRow(title=title, subtitle=subtitle, use_markup=False,
                           model=Gtk.StringList.new([label for label, _ in options]))
        group.add(row)
        values = [value for _, value in options]
        kind = 'choice-bool' if boolean else 'choice'
        self.controls.append((row, settings, key, kind, values))
        row.connect('notify::selected', self.write, settings, key, kind, values)
        return row

    def render(self, *_):
        if self.closed:
            return
        self.updating = True
        try:
            for row, settings, key, kind, options in self.controls:
                value = settings.get_value(key).unpack()
                if kind == 'bool': row.set_active(value)
                elif kind == 'double': row.set_value(value)
                else: row.set_selected(options.index(value) if value in options else Gtk.INVALID_LIST_POSITION)
                row.set_sensitive(self.available and settings.is_writable(key))
            two = self.touchpad.get_boolean('two-finger-scrolling-enabled')
            edge = self.touchpad.get_boolean('edge-scrolling-enabled')
            self.scroll.set_selected(0 if two and edge else (1 if two else (2 if edge else 3)))
            self.scroll.set_sensitive(self.available and all(self.touchpad.is_writable(key) for key in
                ('two-finger-scrolling-enabled', 'edge-scrolling-enabled')))
            for row, key in ((self.tap_drag, 'tap-and-drag'), (self.tap_map, 'tap-button-map')):
                row.set_sensitive(self.available and self.tap.get_active() and self.touchpad.is_writable(key))
            self.drag_lock.set_sensitive(self.available and self.tap.get_active() and self.tap_drag.get_active()
                                          and self.touchpad.is_writable('tap-and-drag-lock'))
        finally:
            self.updating = False

    def write(self, row, _property, settings, key, kind, options):
        if self.closed or self.updating or not self.available:
            return
        if kind == 'bool': success = settings.set_boolean(key, row.get_active())
        elif kind == 'double': success = settings.set_double(key, row.get_value())
        elif row.get_selected() < len(options):
            value = options[row.get_selected()]
            success = settings.set_boolean(key, value) if kind == 'choice-bool' else settings.set_string(key, value)
        else: return
        if not success: self.render()

    def write_scroll(self, row, _property):
        if self.closed or self.updating or not self.available or row.get_selected() > 3:
            return
        two, edge = ((True, True), (True, False), (False, True), (False, False))[row.get_selected()]
        # A second settings instance commits the pair as one dconf transaction.
        settings = Gio.Settings.new('org.gnome.desktop.peripherals.touchpad'); settings.delay()
        if settings.set_boolean('two-finger-scrolling-enabled', two) and settings.set_boolean('edge-scrolling-enabled', edge):
            settings.apply()
        else:
            settings.revert(); self.render()

    def changed(self, *_):
        self.render()
        if not self.closed and not self.refresh_source:
            self.refresh_source = GLib.timeout_add(250, self.refresh_after_change)

    def refresh_after_change(self):
        self.refresh_source = 0; self.refresh(); return GLib.SOURCE_REMOVE

    def refresh(self):
        if self.closed: return
        if self.pending:
            self.again = True; return
        self.pending = True; self.refresh_button.set_sensitive(False)
        future = self.pool.submit(request, 'saffroncore/input-state')
        def completed(result):
            def deliver():
                if self.closed: return GLib.SOURCE_REMOVE
                self.pending = False; self.refresh_button.set_sensitive(True)
                try:
                    state = result.result()
                    if not isinstance(state, dict) or not isinstance(state.get('devices'), list) or len(state['devices']) > 64:
                        raise ValueError('Invalid input state')
                    self.available = True
                    for row in self.device_rows: self.devices.remove(row)
                    self.device_rows.clear()
                    for device in state['devices']:
                        row = Adw.ActionRow(title=str(device.get('name', 'Pointer'))[:128],
                            subtitle='Touchpad' if device.get('kind') == 'touchpad' else 'Mouse or pointer', use_markup=False)
                        row.set_title_lines(2); self.devices.add_row(row); self.device_rows.append(row)
                    if not self.device_rows:
                        row = Adw.ActionRow(title='No pointer device detected',
                            subtitle='Your preferences will apply when supported hardware is connected.', use_markup=False)
                        self.devices.add_row(row); self.device_rows.append(row)
                    pads = sum(device.get('kind') == 'touchpad' for device in state['devices'])
                    pointers = len(state['devices']) - pads
                    self.devices.set_subtitle(f'{pads} touchpad' + ('' if pads == 1 else 's') +
                        f' · {pointers} other pointer' + ('' if pointers == 1 else 's'))
                    self.error.set_title('Some preferences are not supported by this device. Your settings are saved.')
                    self.error.set_revealed(bool(state.get('failures') or state.get('truncated')))
                except Exception:
                    self.available = False
                    self.devices.set_subtitle('Device list unavailable')
                    self.error.set_title('Could not read native pointer settings. Try Refresh or sign out and sign in again.')
                    self.error.set_revealed(True)
                self.render()
                if self.again:
                    self.again = False; self.refresh()
                return GLib.SOURCE_REMOVE
            GLib.idle_add(deliver)
        future.add_done_callback(completed)

    def test_click(self, gesture, count, _x, _y):
        name = {1:'Primary', 2:'Middle', 3:'Secondary'}.get(gesture.get_current_button(), 'Extra')
        self.test_label.set_text(name + (' double click' if count > 1 else ' click'))

    def test_scroll(self, _controller, dx, dy):
        self.test_label.set_text(('Scrolled down' if dy > 0 else 'Scrolled up') if dy else
                                 ('Scrolled right' if dx > 0 else 'Scrolled left'))
        return True

    def cleanup(self):
        if self.closed: return
        self.closed = True
        if self.refresh_source:
            GLib.source_remove(self.refresh_source); self.refresh_source = 0
        for settings, handler in self.handlers: settings.disconnect(handler)
        self.handlers.clear()
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.test_label.set_text('Click or scroll here')
