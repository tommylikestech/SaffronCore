"""One bounded consent window; xdg-desktop-portal-wlr still owns capture.

The dmenu chooser contract supplies output names on stdin. Only an explicitly
confirmed, still-connected output is written to stdout. Cancellation writes
nothing. No thumbnail capture, credential handling or persistent permission.
SaffronCore Project, 2026. GPL-3.0-or-later.
"""
from concurrent.futures import ThreadPoolExecutor
import fcntl
import logging
import os
from pathlib import Path
import select
import signal
import stat
import sys
import time
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gdk, Gio, GLib, Gtk
from ipc import request

MAX_INPUT = 16384
MAX_OUTPUTS = 32


def parse_outputs(data):
    if not data or len(data) > MAX_INPUT:
        raise ValueError('Invalid screen list size')
    names = data.decode('utf-8', errors='strict').splitlines()
    if not names or len(names) > MAX_OUTPUTS:
        raise ValueError('Invalid screen count')
    if any(not name or len(name) > 128 or not name.isprintable() or
           any(char.isspace() for char in name) for name in names):
        raise ValueError('Invalid screen identifier')
    return tuple(dict.fromkeys(names))


def read_outputs():
    data = bytearray(); deadline = time.monotonic() + 2
    while len(data) <= MAX_INPUT:
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not select.select([0], [], [], remaining)[0]:
            raise ValueError('Screen list did not finish')
        chunk = os.read(0, MAX_INPUT + 1 - len(data))
        if not chunk:
            return parse_outputs(data)
        data.extend(chunk)
    raise ValueError('Screen list is too large')


def session_guard():
    runtime = Path(os.environ['XDG_RUNTIME_DIR']) / 'saffroncore-native'
    details = runtime.lstat()
    if (not stat.S_ISDIR(details.st_mode) or details.st_uid != os.getuid() or
            details.st_mode & 0o077):
        raise ValueError('Native session directory unavailable')
    endpoint = runtime / 'wayfire.sock'; details = endpoint.lstat()
    if not stat.S_ISSOCK(details.st_mode) or details.st_uid != os.getuid():
        raise ValueError('Native compositor unavailable')
    os.environ['WAYFIRE_SOCKET'] = str(endpoint)
    descriptor = os.open(runtime / 'share-picker.lock',
                         os.O_CREAT | os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)
    try:
        details = os.fstat(descriptor)
        if not stat.S_ISREG(details.st_mode) or details.st_uid != os.getuid() or details.st_mode & 0o077:
            raise ValueError('Invalid consent lock file')
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BaseException:
        os.close(descriptor)
        raise
    # Keep this descriptor/inode until process exit; unlinking permits a race.
    return descriptor


class SharePicker(Adw.Application):
    def __init__(self, outputs):
        super().__init__(application_id='org.saffroncore.ScreenShare',
                         flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.offered = outputs
        self.selected = None
        self.result = None
        self.closed = self.pending = self.ready = False
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='share-consent')
        self.window = None
        self.monitor_handler = self.timeout = self.owner_watch = 0
        self.signal_sources = []
        self.monitors = None
        self.connect('activate', self.activate_picker)

    def activate_picker(self, *_):
        self.window = Adw.ApplicationWindow(application=self, title='Share a screen — SaffronCore',
                                           default_width=480, default_height=410)
        self.window.add_css_class('saffroncore-share')
        self.window.connect('close-request', lambda *_: (self.finish(), True)[1])
        toolbar = Adw.ToolbarView(); self.window.set_content(toolbar)
        header = Adw.HeaderBar(); toolbar.add_top_bar(header)
        header.set_title_widget(Gtk.Label(label='SaffronCore'))
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18,
                       margin_start=24, margin_end=24, margin_top=8, margin_bottom=24)
        toolbar.set_content(body)
        logo = Gtk.Image.new_from_icon_name('saffroncore'); logo.set_pixel_size(44); body.append(logo)
        title = Gtk.Label(label='Share a screen'); title.add_css_class('title-1'); body.append(title)
        explanation = Gtk.Label(label='Choose what the requesting app can see. Everything on that screen, including notifications, may be visible.',
                                wrap=True, xalign=0)
        explanation.set_max_width_chars(46); body.append(explanation)
        self.status = Gtk.Label(label='Checking available screens…', wrap=True, xalign=0)
        self.status.add_css_class('dim-label'); body.append(self.status)
        self.list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self.list.add_css_class('boxed-list')
        self.scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,
                                   min_content_height=72, max_content_height=240,
                                   propagate_natural_height=True)
        self.scroll.set_child(self.list); body.append(self.scroll)
        actions = Gtk.Box(spacing=12, homogeneous=True)
        cancel = Gtk.Button(label='Cancel'); cancel.connect('clicked', lambda *_: self.finish())
        self.share = Gtk.Button(label='Share screen', sensitive=False)
        self.share.add_css_class('suggested-action'); self.share.connect('clicked', self.confirm)
        actions.append(cancel); actions.append(self.share); body.append(actions)
        keys = Gtk.EventControllerKey(); keys.connect('key-pressed', self.key_pressed); self.window.add_controller(keys)
        self.window.set_default_widget(cancel)
        self.monitors = Gdk.Display.get_default().get_monitors()
        self.monitor_handler = self.monitors.connect('items-changed', self.outputs_changed)
        provider = Gtk.CssProvider()
        provider.load_from_string('.saffroncore-share { font-family: Inter, sans-serif; } '
            '.saffroncore-share .suggested-action { background: #dfa97d; color: #211a14; }')
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), provider,
                                                   Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.owner_watch = Gio.bus_watch_name(Gio.BusType.SESSION,
            'org.freedesktop.impl.portal.desktop.wlr', Gio.BusNameWatcherFlags.NONE,
            lambda *_: None, lambda *_: self.finish())
        self.timeout = GLib.timeout_add_seconds(120, self.expired)
        for signum in (signal.SIGTERM, signal.SIGINT):
            self.signal_sources.append(GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signum, self.expired))
        self.outputs_changed(initial=True)
        self.window.set_focus(cancel)
        self.window.present()
        self.check_unlocked(self.initial_ready)

    def connected(self):
        outputs = {}
        for index in range(min(self.monitors.get_n_items(), MAX_OUTPUTS)):
            monitor = self.monitors.get_item(index)
            connector = monitor.get_connector()
            if connector in self.offered and monitor.is_valid():
                model = monitor.get_model() or 'Display'
                geometry = monitor.get_geometry()
                outputs[connector] = (str(model)[:128], geometry.width, geometry.height)
        return outputs

    def outputs_changed(self, *_args, initial=False):
        if self.closed:
            return
        previous = self.selected
        self.updating_outputs = True
        self.list.remove_all()
        self.selected = None
        outputs = self.connected()
        chosen = None
        group = None
        for connector, (model, width, height) in outputs.items():
            row = Adw.ActionRow(title=model, subtitle=f'{connector} · {width} × {height}',
                                use_markup=False, activatable=True, selectable=False)
            row.add_prefix(Gtk.Image.new_from_icon_name('video-display-symbolic'))
            choice = Gtk.CheckButton(valign=Gtk.Align.CENTER)
            choice.update_property([Gtk.AccessibleProperty.LABEL], [f'Share {connector}'])
            if group:
                choice.set_group(group)
            else:
                group = choice
            choice.connect('toggled', self.choose_output, connector)
            row.add_suffix(choice)
            row.set_activatable_widget(choice)
            self.list.append(row)
            if connector == previous or (initial and len(outputs) == 1):
                chosen = choice
        self.updating_outputs = False
        if chosen:
            chosen.set_active(True)
        self.scroll.set_min_content_height(min(216, max(72, len(outputs) * 64)))
        self.status.set_text('Select a screen, then choose Share screen.' if outputs else 'No available screen. Cancel and try again after connecting a display.')
        self.update_button()

    def choose_output(self, choice, connector):
        if getattr(self, 'updating_outputs', False):
            return
        if choice.get_active():
            self.selected = connector
        elif self.selected == connector:
            self.selected = None
        self.update_button()

    def update_button(self):
        self.share.set_sensitive(self.ready and bool(self.selected) and not self.pending)

    def check_unlocked(self, accepted):
        if self.closed or self.pending:
            return
        self.pending = True; self.update_button()
        future = self.pool.submit(request, 'saffroncore/session-state')
        def completed(result):
            def deliver():
                if self.closed:
                    return False
                self.pending = False
                try:
                    state = result.result()
                    valid = isinstance(state, dict) and state.get('locked') is False and state.get('output-count', 0) > 0
                except Exception:
                    valid = False
                if valid:
                    accepted()
                    if not self.closed:
                        self.update_button()
                else:
                    self.finish()
                return False
            GLib.idle_add(deliver)
        future.add_done_callback(completed)

    def initial_ready(self):
        self.ready = True

    def confirm(self, *_):
        selected = self.selected
        if not self.ready or selected not in self.connected():
            return
        def accepted():
            if selected == self.selected and selected in self.connected():
                self.finish(selected)
            else:
                self.status.set_text('The connected screens changed. Choose a screen again.')
        self.check_unlocked(accepted)

    def key_pressed(self, _controller, key, _code, _modifiers):
        if key == Gdk.KEY_Escape:
            self.finish(); return True
        return False

    def expired(self):
        self.finish(); return False

    def finish(self, selected=None):
        if self.closed:
            return
        self.closed = True
        self.result = selected
        if self.monitor_handler:
            self.monitors.disconnect(self.monitor_handler)
        if self.owner_watch:
            Gio.bus_unwatch_name(self.owner_watch)
        if self.timeout:
            GLib.source_remove(self.timeout)
        for source in self.signal_sources:
            GLib.source_remove(source)
        self.pool.shutdown(wait=False, cancel_futures=True)
        if self.window:
            self.window.destroy()
        self.quit()


def main():
    descriptor = None
    try:
        if os.environ.get('XDG_SESSION_DESKTOP') != 'saffroncore-native':
            raise ValueError('Native session required')
        outputs = read_outputs(); descriptor = session_guard()
        application = SharePicker(outputs); application.run([])
        if application.result:
            print(application.result, flush=True)
        return 0
    except (OSError, ValueError, KeyError, UnicodeError) as error:
        logging.warning('Screen sharing was declined: %s', error)
        return 1
    finally:
        if descriptor is not None:
            os.close(descriptor)


if __name__ == '__main__':
    sys.exit(main())
