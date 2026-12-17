"""On-demand native notification history backed by the existing mako service.

No second store, notification polling, remote images or provider commands.
GPL-3.0-or-later, SaffronCore Project 2026.
"""
import logging
from itertools import islice
from gi.repository import Gio, GLib, Gtk, Pango
from gi.repository import Gtk4LayerShell as Layer
from productivity import clean

DEST = 'org.freedesktop.Notifications'
PATH = '/fr/emersion/Mako'
IFACE = 'fr.emersion.Mako'


def bounded_messages(reply):
    array = reply.get_child_value(0)
    items = []
    for index in range(min(50, array.n_children())):
        entry = array.get_child_value(index)
        if entry.get_size() <= 32768:
            items.append(entry.unpack())
            continue
        # Retain dismissal for an oversized message without materializing its
        # body, images or action dictionary as Python objects. Other messages
        # remain usable; one large body cannot block the entire history view.
        identifier = entry.lookup_value('id', GLib.VariantType.new('u'))
        if identifier:
            items.append({'id': identifier.get_uint32(),
                'summary': 'Message too large for this view',
                'body': 'Open the application to read it, or dismiss this notification.',
                'actions': {}})
    return items


class NotificationMenu:
    def __init__(self, view):
        self.view = view
        self.bus = view.desktop.get_dbus_connection()
        self.guard = view.desktop.productivity.unlocked
        self.generation = 0
        self.cancel = None
        self.busy = False
        self.subscription = 0
        self.refresh_timer = 0
        self.closed = False
        self.button = Gtk.MenuButton(label='Notifications', always_show_arrow=True)
        self.popover = Gtk.Popover()
        self.popover.set_position(Gtk.PositionType.BOTTOM)
        self.button.set_popover(self.popover)
        self.popover.connect('map', self.opened)
        self.popover.connect('unmap', self.hidden)
        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, width_request=320)
        header = Gtk.Box(spacing=8)
        header.append(Gtk.Label(label='Notifications', xalign=0, hexpand=True,
                                css_classes=['control-title']))
        self.refresh_button = Gtk.Button(icon_name='view-refresh-symbolic', tooltip_text='Refresh notifications')
        self.refresh_button.connect('clicked', lambda *_: self.refresh())
        header.append(self.refresh_button)
        panel.append(header)
        self.status = Gtk.Label(xalign=0, wrap=True, max_width_chars=38, css_classes=['caption'])
        panel.append(self.status)
        self.rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,
            vscrollbar_policy=Gtk.PolicyType.AUTOMATIC, propagate_natural_height=True,
            max_content_height=360, min_content_height=60)
        self.scroll.set_child(self.rows)
        panel.append(self.scroll)
        self.popover.set_child(panel)

    def clear(self):
        while self.rows.get_first_child():
            self.rows.remove(self.rows.get_first_child())

    def opened(self, *_):
        if self.closed:
            return
        Layer.set_keyboard_mode(self.view.window, Layer.KeyboardMode.ON_DEMAND)
        self.subscription = self.bus.signal_subscribe(DEST, DEST, 'NotificationClosed',
            '/org/freedesktop/Notifications', None, Gio.DBusSignalFlags.NONE, self.notification_closed)
        self.refresh()

    def hidden(self, *_):
        self.generation += 1
        if self.cancel:
            self.cancel.cancel()
            self.cancel = None
        if self.subscription:
            self.bus.signal_unsubscribe(self.subscription)
            self.subscription = 0
        if self.refresh_timer:
            GLib.source_remove(self.refresh_timer)
            self.refresh_timer = 0
        self.busy = False
        self.clear()
        self.status.set_label('')

    def notification_closed(self, *_):
        # Only listen while the menu is mapped. Coalesce bursts of expirations.
        if not self.refresh_timer:
            def later():
                self.refresh_timer = 0
                self.refresh()
                return False
            self.refresh_timer = GLib.timeout_add(200, later)

    def active(self, generation):
        return not self.closed and self.popover.get_mapped() and generation == self.generation

    def denied(self, generation):
        if self.active(generation):
            self.popover.popdown()

    def call(self, method, args, reply, done, generation):
        def finished(bus, result):
            try:
                reply_value = bus.call_finish(result)
                value = (bounded_messages(reply_value),) if reply == '(aa{sv})' else reply_value.unpack()
            except GLib.Error as error:
                if self.active(generation):
                    logging.warning('Native notification method %s failed (code %s)', method, error.code)
                    self.busy = False
                    self.clear()
                    self.status.set_label('Notifications are unavailable. Try Refresh.')
                return
            if self.active(generation):
                done(value)
        self.bus.call(DEST, PATH, IFACE, method, args, GLib.VariantType.new(reply),
            Gio.DBusCallFlags.NO_AUTO_START, 3000, self.cancel, finished)

    def refresh(self):
        if self.closed or not self.popover.get_mapped() or self.busy:
            return
        self.busy = True
        self.generation += 1
        generation = self.generation
        if self.cancel:
            self.cancel.cancel()
        self.cancel = Gio.Cancellable()
        # Keep the button's input target stable under the pointer. The busy
        # guard coalesces repeat clicks without disabling/re-enabling its grab.
        self.status.set_label('Checking notifications…')
        results = {}
        def received(kind, value):
            results[kind] = value[0]
            if len(results) == 2:
                self.guard(lambda: self.render(results, generation), lambda: self.denied(generation))
        def load():
            if not self.active(generation):
                return
            for kind, method in (('active', 'ListNotifications'), ('history', 'ListHistory')):
                self.call(method, None, '(aa{sv})', lambda value, k=kind: received(k, value), generation)
        self.guard(load, lambda: self.denied(generation))

    def render(self, results, generation):
        if not self.active(generation):
            return
        self.busy = False
        self.clear()
        count = 0
        seen = set()
        for kind, label in (('active', 'Active'), ('history', 'Recent history')):
            items = results[kind][:50]
            if not items:
                continue
            self.rows.append(Gtk.Label(label=label, xalign=0, css_classes=['caption']))
            for item in items:
                identifier = item.get('id')
                if not isinstance(identifier, int) or not 0 < identifier <= 0xffffffff or identifier in seen:
                    continue
                seen.add(identifier)
                count += 1
                card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, css_classes=['notification-card'])
                review = item.get('desktop-entry') == 'org.saffroncore.FileCheck'
                body_box = card
                if review:
                    # Only a fixed local destination. Never replay a stale action,
                    # run a supplied command or trust a filename in history.
                    body_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
                    link = Gtk.Button(child=body_box, css_classes=['flat'], tooltip_text='Review in Security')
                    link.connect('clicked', self.review_file)
                    card.append(link)
                name = 'File Check' if review else clean(item.get('app-name'), 64) or 'Application'
                body_box.append(Gtk.Label(label=name,
                    xalign=0, max_width_chars=32, ellipsize=Pango.EllipsizeMode.END, css_classes=['caption']))
                body_box.append(Gtk.Label(label=clean(item.get('summary'), 160) or 'Notification',
                    xalign=0, wrap=True, lines=2, max_width_chars=32, ellipsize=Pango.EllipsizeMode.END,
                    css_classes=['control-title']))
                body = clean(item.get('body'), 500)
                if body:
                    body_box.append(Gtk.Label(label=body, xalign=0, wrap=True, lines=3,
                        max_width_chars=36, ellipsize=Pango.EllipsizeMode.END))
                if review:
                    body_box.append(Gtk.Label(label='Review in Security  →', xalign=0, css_classes=['accent']))
                if kind == 'active':
                    controls = Gtk.Box(spacing=4)
                    actions = item.get('actions', {})
                    if not review and isinstance(actions, dict):
                        for action, title in islice(actions.items(), 2):
                            if not isinstance(action, str) or not 0 < len(action) <= 128:
                                continue
                            title = clean(title, 24)
                            if not title:
                                continue
                            button = Gtk.Button(label=title)
                            button.get_child().set_max_width_chars(14)
                            button.get_child().set_ellipsize(Pango.EllipsizeMode.END)
                            button.connect('clicked', lambda _b, i=identifier, a=action:
                                self.perform('InvokeAction', GLib.Variant('(us)', (i, a))))
                            controls.append(button)
                    dismiss = Gtk.Button(icon_name='window-close-symbolic', tooltip_text='Dismiss notification',
                                         hexpand=True, halign=Gtk.Align.END)
                    dismiss.connect('clicked', lambda _b, i=identifier: self.perform('DismissNotifications',
                        GLib.Variant('(a{sv})', ({'id': GLib.Variant('u', i), 'history': GLib.Variant('b', True)},))))
                    controls.append(dismiss)
                    card.append(controls)
                self.rows.append(card)
        self.status.set_label('Refresh to check for new notifications.' if count else 'All caught up. Refresh to check for new notifications.')

    def review_file(self, *_):
        generation = self.generation
        def open_home():
            if self.active(generation):
                try:
                    Gio.Subprocess.new(['/usr/bin/saffroncore-welcome', '--page', 'security'],
                                       Gio.SubprocessFlags.NONE)
                    self.view.hide()
                except GLib.Error:
                    self.status.set_label('Could not open Home. Try Security from the App Library.')
        self.guard(open_home, lambda: self.denied(generation))

    def perform(self, method, args):
        if self.busy or not self.popover.get_mapped() or self.closed:
            return
        self.busy = True
        generation = self.generation
        def finished(_value):
            self.busy = False
            self.refresh()
        def invoke():
            if self.active(generation):
                self.call(method, args, '()', finished, generation)
        self.guard(invoke, lambda: self.denied(generation))

    def close(self):
        self.closed = True
        self.popover.popdown()
        self.hidden()
