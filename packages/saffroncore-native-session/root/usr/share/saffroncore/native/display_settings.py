"""Home display controls with an independent, time-limited preview guardian."""
from concurrent.futures import ThreadPoolExecutor
import copy
import json
import logging
from pathlib import Path
import selectors
import subprocess
import sys
import time
from gi.repository import Adw, Gdk, GLib, Gtk
import displays


class DisplayDialog(Adw.Dialog):
    def __init__(self):
        super().__init__(title='Displays', content_width=640, content_height=680)
        self.add_css_class('native-device-settings')
        self.closed = self.updating = self.pending = False
        self.outputs = self.draft = []
        self.selected = 0
        self.process = None
        self.confirmation = None
        self.refresh_timer = self.render_timer = self.countdown = 0
        self.monitor_connections = []
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='home-displays')
        self.connect('closed', lambda *_: self.cleanup())
        toolbar = Adw.ToolbarView(); self.set_child(toolbar)
        header = Adw.HeaderBar(); toolbar.add_top_bar(header)
        self.refresh_button = Gtk.Button(icon_name='view-refresh-symbolic', tooltip_text='Refresh connected displays')
        self.refresh_button.connect('clicked', lambda *_: self.refresh())
        header.pack_end(self.refresh_button)
        self.error = Adw.Banner(title='', revealed=False); toolbar.add_top_bar(self.error)
        page = Adw.PreferencesPage(); toolbar.set_content(page)
        self.group = Adw.PreferencesGroup(title='Display')
        page.add(self.group)
        self.device = Adw.ComboRow(title='Monitor', use_markup=False)
        self.device.connect('notify::selected', self.select_device)
        self.group.add(self.device)
        self.enabled = Adw.SwitchRow(title='Use this display', use_markup=False)
        self.enabled.connect('notify::active', lambda row, _: self.edit('enabled', row.get_active()))
        self.group.add(self.enabled)
        self.mode = Adw.ComboRow(title='Resolution and refresh rate', use_markup=False)
        self.mode.connect('notify::selected', self.choose_mode); self.group.add(self.mode)
        self.scale = Adw.ComboRow(title='Scale', subtitle='Larger values make text and controls larger.', use_markup=False)
        self.scale.connect('notify::selected', self.choose_scale); self.group.add(self.scale)
        self.orientation = Adw.ComboRow(title='Orientation', use_markup=False,
            model=Gtk.StringList.new(['Landscape', 'Portrait · left', 'Landscape · inverted', 'Portrait · right',
                                     'Landscape · flipped', 'Portrait · left, flipped',
                                     'Landscape · inverted, flipped', 'Portrait · right, flipped']))
        self.orientation.connect('notify::selected', self.choose_orientation); self.group.add(self.orientation)
        self.arrangement = Adw.PreferencesGroup(title='Arrangement',
            description='Displays must touch along an edge. Mirroring is not available in this preview.')
        page.add(self.arrangement)
        self.relative = Adw.ComboRow(title='Place beside', use_markup=False)
        self.arrangement.add(self.relative)
        self.placement = Adw.ComboRow(title='Position', use_markup=False,
            model=Gtk.StringList.new(['Custom coordinates', 'To the right', 'To the left', 'Above', 'Below']))
        self.placement.connect('notify::selected', self.place); self.arrangement.add(self.placement)
        self.x = Adw.SpinRow(title='Horizontal position', adjustment=Gtk.Adjustment(lower=-32768, upper=32768, step_increment=1, page_increment=10))
        self.y = Adw.SpinRow(title='Vertical position', adjustment=Gtk.Adjustment(lower=-32768, upper=32768, step_increment=1, page_increment=10))
        for row, key in ((self.x, 'x'), (self.y, 'y')):
            row.connect('notify::value', lambda widget, _, k=key: self.edit(k, round(widget.get_value())))
            self.arrangement.add(row)
        actions = Adw.PreferencesGroup(); page.add(actions)
        self.status = Gtk.Label(label='Reading connected displays…', wrap=True, xalign=0, css_classes=['caption'])
        actions.add(self.status)
        buttons = Gtk.Box(spacing=12, margin_top=12)
        self.reset_button = Gtk.Button(label='Automatic layout')
        self.reset_button.connect('clicked', self.reset)
        self.apply_button = Gtk.Button(label='Preview changes', css_classes=['suggested-action'])
        self.apply_button.connect('clicked', lambda *_: self.preview())
        buttons.append(self.reset_button); buttons.append(self.apply_button); actions.add(buttons)
        self.monitors = Gdk.Display.get_default().get_monitors()
        self.monitor_handler = self.monitors.connect('items-changed', self.monitors_changed)
        self.monitors_changed()
        self.refresh()

    def monitors_changed(self, *_):
        for monitor, handler in self.monitor_connections:
            monitor.disconnect(handler)
        self.monitor_connections = []
        for monitor in self.monitors:
            for key in ('geometry', 'scale-factor', 'refresh-rate'):
                self.monitor_connections.append((monitor, monitor.connect('notify::'+key, self.queue_refresh)))
        self.queue_refresh()

    def queue_refresh(self, *_):
        if not self.closed and not self.pending and not self.refresh_timer:
            def changed():
                self.refresh_timer = 0
                self.refresh()
                return False
            self.refresh_timer = GLib.timeout_add(150, changed)

    def refresh(self, preserve_error=False):
        if self.closed or self.pending:
            return
        self.pending = True; self.sensitivity()
        def collect():
            try: result, error = displays.snapshot(), None
            except Exception as exception: result, error = None, str(exception)
            GLib.idle_add(finish, result, error)
        def finish(result, error):
            self.pending = False
            if self.closed:
                return False
            if error or not preserve_error:
                self.error.set_title(error or ''); self.error.set_revealed(bool(error))
            if result is not None:
                name = self.row()['name'] if self.row() else None
                self.outputs = result; self.draft = displays.layout(result)
                names = [item['name'] for item in result]
                self.selected = names.index(name) if name in names else 0
                self.render()
            self.sensitivity()
            return False
        self.pool.submit(collect)

    def row(self):
        return self.draft[self.selected] if self.draft else None

    def select_device(self, row, _property):
        if not self.updating and row.get_selected() < len(self.outputs):
            self.selected = row.get_selected()
            self.queue_render()

    def queue_render(self):
        if not self.closed and not self.render_timer:
            def update():
                self.render_timer = 0; self.render()
                return False
            self.render_timer = GLib.idle_add(update)

    def render(self):
        if self.closed or not self.outputs:
            return
        self.updating = True
        try:
            original, chosen = self.outputs[self.selected], self.row()
            names = [item['name']+' · '+item['description'] for item in self.outputs]
            current = self.device.get_model()
            if current is None or [current.get_string(i) for i in range(current.get_n_items())] != names:
                self.device.set_model(Gtk.StringList.new(names))
            self.device.set_selected(self.selected)
            self.enabled.set_active(chosen['enabled'])
            self.modes = original['modes']
            self.mode.set_model(Gtk.StringList.new([f"{mode['width']} × {mode['height']}"+
                (f" · {mode['refresh']/1000:g} Hz" if mode['refresh'] else '') for mode in self.modes]))
            self.mode.set_selected(self.modes.index(chosen['mode']) if chosen['mode'] in self.modes else Gtk.INVALID_LIST_POSITION)
            self.scales = sorted(set([.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0, 4.0, chosen['scale']]))
            self.scale.set_model(Gtk.StringList.new([f'{scale*100:g}%' for scale in self.scales]))
            self.scale.set_selected(self.scales.index(chosen['scale']))
            self.orientation.set_selected(displays.TRANSFORMS.index(chosen['transform']))
            self.relative_names = [item['name'] for item in self.draft if item['name'] != chosen['name'] and item['enabled']]
            self.relative.set_model(Gtk.StringList.new(self.relative_names))
            self.relative.set_selected(0 if self.relative_names else Gtk.INVALID_LIST_POSITION)
            self.placement.set_selected(0)
            self.x.set_value(chosen['x']); self.y.set_value(chosen['y'])
            self.arrangement.set_visible(len(self.outputs) > 1)
        finally:
            self.updating = False
        self.sensitivity()

    def edit(self, key, value):
        if not self.closed and not self.updating and not self.pending and self.row():
            previous = copy.deepcopy(self.row())
            self.row()[key] = value
            if key == 'enabled' and value:
                try:
                    displays.validate(self.outputs, self.draft)
                except ValueError:
                    # Disabled heads may omit their old position. Place a newly
                    # enabled display beside the rightmost connected neighbour.
                    others = [item for item in self.draft if item is not self.row() and item['enabled']]
                    if others and self.row()['mode']:
                        other = max(others, key=lambda item: item['x']+displays.size(item)[0])
                        self.row().update(x=other['x']+displays.size(other)[0], y=other['y'])
                        self.queue_render()
            if key in ('mode', 'scale', 'transform') and len(self.draft) == 2 and previous['enabled']:
                other = next(item for item in self.draft if item is not self.row())
                if other['enabled']:
                    old_width, old_height = displays.size(previous)
                    width, height = displays.size(self.row())
                    if other['x'] == previous['x']+old_width:
                        other['x'] = self.row()['x']+width
                    if other['y'] == previous['y']+old_height:
                        other['y'] = self.row()['y']+height
            self.sensitivity()

    def choose_mode(self, row, _property):
        if not self.updating and row.get_selected() < len(getattr(self, 'modes', [])):
            self.edit('mode', copy.deepcopy(self.modes[row.get_selected()]))

    def choose_scale(self, row, _property):
        if not self.updating and row.get_selected() < len(getattr(self, 'scales', [])):
            self.edit('scale', self.scales[row.get_selected()])

    def choose_orientation(self, row, _property):
        if row.get_selected() < len(displays.TRANSFORMS):
            self.edit('transform', displays.TRANSFORMS[row.get_selected()])

    def place(self, row, _property):
        if self.updating or self.pending or not self.row() or not self.row()['mode'] or not row.get_selected():
            return
        index = self.relative.get_selected()
        if index >= len(self.relative_names):
            return
        other = next(item for item in self.draft if item['name'] == self.relative_names[index])
        width, height = displays.size(self.row()); ow, oh = displays.size(other)
        offsets = {1: (ow, 0), 2: (-width, 0), 3: (0, -height), 4: (0, oh)}
        dx, dy = offsets[row.get_selected()]
        self.row().update(x=other['x']+dx, y=other['y']+dy)
        self.queue_render()

    def reset(self, *_):
        if not self.pending and self.outputs:
            self.draft = displays.defaults(self.outputs)
            self.queue_render()

    def sensitivity(self):
        if self.closed:
            return
        enabled = bool(self.row() and self.row()['enabled'])
        available = bool(self.outputs and self.outputs[self.selected]['modes'])
        self.group.set_sensitive(bool(self.outputs) and not self.pending)
        self.enabled.set_sensitive(available and (not enabled or sum(item['enabled'] for item in self.draft) > 1))
        self.arrangement.set_sensitive(available and enabled and not self.pending)
        for control in (self.mode, self.scale, self.orientation):
            control.set_sensitive(available and enabled)
        self.relative.set_sensitive(bool(getattr(self, 'relative_names', [])))
        self.placement.set_sensitive(bool(getattr(self, 'relative_names', [])))
        self.refresh_button.set_sensitive(not self.pending)
        self.reset_button.set_sensitive(bool(self.outputs) and not self.pending)
        valid = False
        try:
            if self.outputs:
                displays.validate(self.outputs, self.draft)
                valid = self.draft != displays.layout(self.outputs)
                self.status.set_text('Changes revert after 20 seconds unless you choose Keep. Only confirmed settings are remembered.' if valid else
                                     'Your current display settings. Refresh to check connected monitors.')
        except (ValueError, KeyError, TypeError) as error:
            self.status.set_text(str(error))
        if self.outputs and not available:
            self.status.set_text('This display is not reporting any supported resolutions. Reconnect it, then refresh to try again.')
        self.apply_button.set_sensitive(valid and not self.pending)

    def preview(self):
        if self.closed or self.pending or not self.outputs:
            return
        try:
            desired = displays.validate(self.outputs, self.draft)
            payload = json.dumps({'baseline': displays.digest(self.outputs), 'outputs': desired}).encode()+b'\n'
            self.process = subprocess.Popen([sys.executable, str(Path(__file__).with_name('display_transaction.py'))],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
        except Exception as error:
            self.error.set_title(str(error)[:300]); self.error.set_revealed(True)
            return
        self.pending = True; self.error.set_revealed(False); self.sensitivity()
        process = self.process
        def work():
            error = None
            try:
                process.stdin.write(payload); process.stdin.flush()
                deadline = time.monotonic()+65
                buffer = bytearray()
                with selectors.DefaultSelector() as selector:
                    selector.register(process.stdout, selectors.EVENT_READ)
                    while True:
                        remaining = deadline-time.monotonic()
                        if remaining <= 0 or not selector.select(remaining):
                            raise TimeoutError('Display preview did not finish')
                        import os
                        data = os.read(process.stdout.fileno(), 4096)
                        if not data:
                            break
                        buffer.extend(data)
                        if len(buffer) > 8192:
                            raise ValueError('Display preview response is too large')
                        while b'\n' in buffer:
                            line, _, rest = buffer.partition(b'\n'); buffer = bytearray(rest)
                            GLib.idle_add(self.message, json.loads(line))
                process.wait(timeout=5)
                if process.returncode:
                    error = 'The display change could not finish. Review the message above and refresh.'
            except Exception as exception:
                error = str(exception)
                logging.warning('Display preview failed: %s', error)
                if process.poll() is None:
                    process.terminate()
                try: process.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    process.kill(); process.wait()
            finally:
                process.stdout.close()
                if not process.stdin.closed:
                    process.stdin.close()
            GLib.idle_add(finish, error)
        def finish(error):
            self.process = None; self.pending = False
            if not self.closed:
                if self.countdown:
                    GLib.source_remove(self.countdown); self.countdown = 0
                if self.confirmation:
                    self.confirmation.close(); self.confirmation = None
                if error and not self.error.get_revealed():
                    self.error.set_title(error[:300]); self.error.set_revealed(True)
                self.refresh(preserve_error=True)
            return False
        self.pool.submit(work)

    def message(self, result):
        if self.closed:
            return False
        phase = result.get('phase')
        if phase == 'preview':
            self.deadline = time.monotonic()+result['seconds']
            self.confirmation = Adw.AlertDialog(heading='Keep these display settings?')
            self.confirmation.add_response('revert', 'Revert')
            self.confirmation.add_response('keep', 'Keep')
            self.confirmation.set_response_appearance('keep', Adw.ResponseAppearance.SUGGESTED)
            self.confirmation.set_default_response('revert')
            self.confirmation.set_close_response('revert')
            self.confirmation.connect('response', lambda _, response: self.respond(response))
            self.tick()
            self.confirmation.present(self)
            self.countdown = GLib.timeout_add_seconds(1, self.tick)
        elif phase == 'error':
            self.error.set_title(result.get('message', 'Display change failed')[:300]); self.error.set_revealed(True)
        return False

    def tick(self):
        seconds = max(0, int(self.deadline-time.monotonic()+.999))
        if self.confirmation:
            self.confirmation.set_body(f'Reverting in {seconds} seconds. If the screen is difficult to read, wait or choose Revert.')
        if not seconds:
            self.countdown = 0
            return False
        return True

    def respond(self, command):
        process = self.process
        if process and process.poll() is None:
            try:
                process.stdin.write((command+'\n').encode()); process.stdin.flush()
            except (BrokenPipeError, ValueError, OSError):
                pass

    def cleanup(self):
        if self.closed:
            return
        self.closed = True
        self.respond('revert')
        if self.process and not self.process.stdin.closed:
            self.process.stdin.close()
        for timer in (self.refresh_timer, self.render_timer, self.countdown):
            if timer:
                GLib.source_remove(timer)
        self.refresh_timer = self.render_timer = self.countdown = 0
        self.monitors.disconnect(self.monitor_handler)
        for monitor, handler in self.monitor_connections:
            monitor.disconnect(handler)
        self.monitor_connections = []
        self.pool.shutdown(wait=False)
