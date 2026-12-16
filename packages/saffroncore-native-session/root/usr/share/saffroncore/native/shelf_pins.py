"""Shelf pin editing, shared by App Library and all native monitors."""
from gi.repository import Gdk, Gtk

KEY = 'favorite-apps'


def place(pins, item, anchor, after):
    """Move relative to a visible pin without losing unavailable apps."""
    if item == anchor or anchor not in pins:
        return pins
    order = [pin for pin in pins if pin != item]
    order.insert(order.index(anchor) + int(after), item)
    return order


def context_menu(tile, app_id, settings):
    def popup(*_):
        if not settings.is_writable(KEY) or not tile.get_mapped():
            return False
        pins = settings.get_strv(KEY)
        popover = Gtk.Popover(has_arrow=False, position=Gtk.PositionType.TOP)
        popover.set_parent(tile)
        actions = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        popover.set_child(actions)
        popover.connect('closed', lambda menu: menu.unparent())

        def add(label, change):
            def select(*_):
                popover.popdown()
                current = settings.get_strv(KEY)
                updated = change(current)
                if current != updated:
                    settings.set_strv(KEY, updated)
            button = Gtk.Button(label=label, css_classes=['flat'])
            button.connect('clicked', select)
            actions.append(button)

        if app_id in pins:
            add('Unpin from Shelf', lambda order: [pin for pin in order if pin != app_id])
            i = pins.index(app_id)
            if i:
                add('Move left', lambda order: place(order, app_id, pins[i-1], False))
            if i+1 < len(pins):
                add('Move right', lambda order: place(order, app_id, pins[i+1], True))
        else:
            add('Pin to Shelf', lambda order: order if app_id in order else [*order, app_id])
        popover.popup()
        return True

    secondary = Gtk.GestureClick(button=Gdk.BUTTON_SECONDARY)
    secondary.connect('pressed', popup)
    tile.add_controller(secondary)
    keys = Gtk.EventControllerKey()
    def key_pressed(_, key, code, state):
        if key == Gdk.KEY_Menu or (key == Gdk.KEY_F10 and state & Gdk.ModifierType.SHIFT_MASK):
            return popup()
        return False
    keys.connect('key-pressed', key_pressed)
    tile.add_controller(keys)


class ShelfDrag:
    """Track only this shelf's own buttons. Never accept external drag data."""
    def __init__(self, box, settings):
        self.settings = settings
        self.source = self.target = None
        drag = Gtk.GestureDrag(button=Gdk.BUTTON_PRIMARY)
        drag.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        drag.connect('drag-begin', self.begin)
        drag.connect('drag-update', self.update)
        drag.connect('drag-end', self.end)
        drag.connect('cancel', self.reset)
        box.add_controller(drag)

    def reset(self, *_):
        if self.source:
            self.source.remove_css_class('pin-moving')
        self.mark(None)
        self.source = None

    def mark(self, target, after=False):
        if self.target:
            self.target.remove_css_class('pin-after')
            self.target.remove_css_class('pin-before')
        self.target, self.after = target, after
        if target:
            target.add_css_class('pin-after' if after else 'pin-before')

    def begin(self, drag, x, y):
        self.reset()
        box = drag.get_widget()
        button = box.pick(x, y, Gtk.PickFlags.DEFAULT)
        while button and button.get_parent() != box:
            button = button.get_parent()
        if not getattr(button, 'shelf_id', None) or not self.settings.is_writable(KEY):
            drag.set_state(Gtk.EventSequenceState.DENIED)
            return
        self.source, self.x, self.y = button, x, y

    def update(self, drag, dx, dy):
        box = drag.get_widget()
        if not self.source or self.source.get_parent() != box:
            return
        if not self.source.has_css_class('pin-moving'):
            if abs(dx) < 8:
                return
            drag.set_state(Gtk.EventSequenceState.CLAIMED)
            self.source.add_css_class('pin-moving')
        x, y = self.x + dx, self.y + dy
        if y < -12 or y > box.get_height()+12 or x < -8 or x > box.get_width()+8:
            self.mark(None)
            return
        pins = self.settings.get_strv(KEY)
        targets = [b for b in box if getattr(b, 'shelf_id', None) in pins]
        if not targets:
            self.mark(None)
            return
        rtl = box.get_direction() == Gtk.TextDirection.RTL
        def center(b):
            rect = b.get_allocation()
            return rect.x + rect.width/2
        target = min(targets, key=lambda b: abs(x - center(b)))
        if target == self.source:
            self.mark(None)
            return
        after = ((dx > 0) if self.source.shelf_id in pins else (x > center(target))) != rtl
        self.mark(target, after)

    def end(self, drag, dx, dy):
        if not self.source:
            return
        box = drag.get_widget()
        if self.source.get_parent() == box and self.target and self.target.get_parent() == box:
            pins = self.settings.get_strv(KEY)
            order = place(pins, self.source.shelf_id, self.target.shelf_id, self.after)
            self.reset()
            if order != pins:
                self.settings.set_strv(KEY, order)
        else:
            self.reset()
