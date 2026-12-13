"""Top-edge and keyboard-accessible native Productivity Bar."""
from gi.repository import Gdk, Gio, GLib, Gtk, Pango
from gi.repository import Gtk4LayerShell as Layer
from notifications import NotificationMenu

class ProductivityView:
    def __init__(self, desktop, monitor):
        self.desktop, self.monitor = desktop, monitor
        self.keyboard = self.expanded = False
        self.closed = False
        self.hide_timer = 0
        self.hover = False
        self.structure = None
        self.window = desktop.surface(monitor,'productivity',Layer.Layer.TOP,[Layer.Edge.TOP],Layer.KeyboardMode.NONE)
        Layer.set_margin(self.window,Layer.Edge.TOP,6)
        self.root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.reveal = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN,transition_duration=180)
        self.reveal.set_visible(False)
        self.reveal.connect('notify::child-revealed',self.reveal_changed)
        self.card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12,css_classes=['productivity-card'])
        self.card.set_size_request(min(330,max(220,monitor.get_geometry().width-48)),-1)
        header = Gtk.Box(spacing=8)
        self.clock = Gtk.Label(xalign=0,hexpand=True,css_classes=['caption'])
        desktop.clocks.append(self.clock)
        header.append(self.clock)
        self.focus = Gtk.Button(label='Focus')
        self.focus.connect('clicked',lambda *_:desktop.productivity.unlocked(desktop.focus.toggle))
        header.append(self.focus)
        self.close_button = Gtk.Button(icon_name='window-close-symbolic')
        self.close_button.connect('clicked',self.dismiss)
        header.append(self.close_button)
        self.card.append(header)
        self.content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8)
        self.card.append(self.content)
        self.notifications = NotificationMenu(self)
        self.notifications.popover.connect('closed',self.menu_closed)
        self.card.append(self.notifications.button)
        self.reveal.set_child(self.card)
        self.root.append(self.reveal)
        self.window.set_child(self.root)
        motion = Gtk.EventControllerMotion()
        motion.connect('enter',self.enter)
        motion.connect('leave',self.leave)
        self.root.add_controller(motion)
        keys = Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keys.connect('key-pressed',self.key)
        self.window.add_controller(keys)
        self.edge = desktop.surface(monitor,'productivity-edge',Layer.Layer.TOP,
            [Layer.Edge.TOP])
        # Reserve only the chosen third, without changing the work area.
        self.edge.set_default_size(max(1,monitor.get_geometry().width//3),3)
        edge_box = Gtk.Button(height_request=3,width_request=1,focusable=False,css_classes=['productivity-edge'])
        edge_box.update_property([Gtk.AccessibleProperty.LABEL],['Reveal Productivity Bar'])
        edge_box.connect('clicked',lambda *_:self.show(True))
        edge_motion = Gtk.EventControllerMotion()
        edge_motion.connect('enter',self.enter)
        edge_motion.connect('leave',self.leave)
        edge_box.add_controller(edge_motion)
        self.edge.set_child(edge_box)
        self.render()
        self.layout()

    def reveal_changed(self, *_):
        if not self.closed and not self.reveal.get_reveal_child() and not self.reveal.get_child_revealed():
            self.window.set_visible(False)

    def menu_closed(self, *_):
        if self.live() and not self.keyboard:
            Layer.set_keyboard_mode(self.window,Layer.KeyboardMode.NONE)
            if not self.hover:
                self.leave()

    def dismiss(self, *_):
        if not self.desktop.preferences.get_boolean('productivity-auto-hide'):
            self.desktop.preferences.set_boolean('productivity-auto-hide',True)
        self.hide()

    def enter(self,*_):
        if self.closed:
            return
        self.hover = True
        if self.hide_timer:
            GLib.source_remove(self.hide_timer)
            self.hide_timer = 0
        if not self.expanded:
            self.show()
        else:
            self.sync_banners()

    def leave(self,*_):
        if self.closed:
            return
        self.hover = False
        if not self.hide_timer:
            def later():
                self.hide_timer = 0
                if not self.hover and not self.notifications.popover.get_visible() and Layer.get_keyboard_mode(self.window) == Layer.KeyboardMode.NONE:
                    self.hide()
                return False
            self.hide_timer = GLib.timeout_add(450,later)

    def key(self,_controller,key,*_):
        if key == Gdk.KEY_Escape:
            self.hide()
            return True
        return False

    def show(self,keyboard=False):
        if not self.live() or not self.desktop.preferences.get_boolean('show-productivity-bar'):
            return
        self.keyboard = keyboard
        self.expanded = True
        self.layout()
        if keyboard:
            Layer.set_keyboard_mode(self.window,Layer.KeyboardMode.ON_DEMAND)
            self.window.present()
            self.focus.grab_focus()

    def hide(self):
        if not self.live():
            return
        self.notifications.popover.popdown()
        self.keyboard = self.expanded = False
        Layer.set_keyboard_mode(self.window,Layer.KeyboardMode.NONE)
        self.layout()

    def live(self):
        if self.closed:
            return False
        # GTK destroys layer surfaces when their monitor disappears. Compositor
        # events can arrive before the coalesced monitor rebuild; never show a
        # destroyed window again during that interval.
        if not self.monitor.is_valid():
            self.close()
            return False
        return True

    def layout(self):
        if not self.live():
            return
        settings = self.desktop.preferences
        position = settings.get_string('productivity-position')
        for edge,name in ((Layer.Edge.LEFT,'left'),(Layer.Edge.RIGHT,'right')):
            Layer.set_anchor(self.edge,edge,position==name)
            Layer.set_anchor(self.window,edge,position==name)
            Layer.set_margin(self.window,edge,12 if position==name else 0)
        active = next((v for v in self.desktop.views if v.get('activated')),None)
        fullscreen = bool(active and active.get('fullscreen'))
        blocked = bool(self.desktop.library or self.desktop.spaces.window or fullscreen)
        enabled = settings.get_boolean('show-productivity-bar') and not blocked
        automatic = settings.get_boolean('productivity-auto-hide')
        if not enabled:
            self.notifications.popover.popdown()
            self.keyboard = self.expanded = self.hover = False
            Layer.set_keyboard_mode(self.window,Layer.KeyboardMode.NONE)
        self.close_button.set_tooltip_text('Close Productivity Bar' if automatic else 'Switch to auto-hide')
        self.edge.set_visible(enabled and automatic)
        visible = enabled and (self.expanded or not automatic)
        duration = 180 if enabled and self.desktop.interface.get_boolean('enable-animations') else 0
        self.reveal.set_transition_duration(duration)
        if visible:
            self.reveal.set_visible(True)
            self.window.set_visible(True)
        self.reveal.set_reveal_child(visible)
        if not visible and (not duration or not self.reveal.get_child_revealed()):
            self.window.set_visible(False)
        self.sync_banners()
        # Change the surface alpha, keeping labels and controls fully legible.
        alpha = settings.get_int('productivity-opacity')/100
        if getattr(self,'alpha',None) == alpha:
            return
        self.alpha = alpha
        provider = Gtk.CssProvider()
        provider.load_from_string(f'.productivity-card {{ background: rgba(24,30,51,{alpha}); }}')
        if getattr(self,'alpha_provider',None):
            self.card.get_style_context().remove_provider(self.alpha_provider)
        self.alpha_provider = provider
        self.card.get_style_context().add_provider(provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION+1)

    def render(self):
        if not self.live():
            return
        desk = self.desktop
        self.focus.set_label(desk.focus.text)
        items = [('media',m['key'],m) for m in desk.productivity.media()]
        items += [('activity',key,value) for key,value in desk.productivity.providers.items()]
        selected = items[desk.productivity_selection%len(items)] if items else ('empty',None,{})
        kind,key,item = selected
        structure = (kind,key,tuple(item.get('actions',{}).items()),len(items))
        if structure != self.structure:
            self.structure = structure
            while self.content.get_first_child():
                self.content.remove(self.content.get_first_child())
            row = Gtk.Box(spacing=12)
            self.art = Gtk.Image(icon_name=item.get('icon','audio-x-generic-symbolic'),pixel_size=40)
            row.append(self.art)
            text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=4,hexpand=True)
            self.title = Gtk.Label(xalign=0,max_width_chars=28,ellipsize=Pango.EllipsizeMode.END,css_classes=['control-title'])
            self.subtitle = Gtk.Label(xalign=0,max_width_chars=32,ellipsize=Pango.EllipsizeMode.END,css_classes=['caption'])
            text.append(self.title);text.append(self.subtitle);row.append(text)
            self.content.append(row)
            self.progress = Gtk.ProgressBar()
            self.content.append(self.progress)
            controls = Gtk.Box(spacing=6,halign=Gtk.Align.CENTER)
            self.buttons = {}
            if kind == 'media':
                for method,icon,label in [('Previous','media-skip-backward-symbolic','Previous'),('PlayPause','media-playback-pause-symbolic','Pause'),('Next','media-skip-forward-symbolic','Next')]:
                    btn = Gtk.Button(icon_name=icon,tooltip_text=label)
                    btn.connect('clicked',lambda _b,m=method,n=key:desk.productivity.media_command(n,m))
                    controls.append(btn);self.buttons[method]=btn
            elif kind == 'activity':
                for action,label in item['actions'].items():
                    btn = Gtk.Button(label=label)
                    btn.connect('clicked',lambda _b,a=action,k=key:desk.productivity.invoke(k,a))
                    controls.append(btn)
            if len(items)>1:
                cycle = Gtk.Button(icon_name='view-more-symbolic',tooltip_text='Next activity')
                cycle.connect('clicked',lambda *_:desk.cycle_productivity())
                controls.append(cycle)
            self.content.append(controls)
        self.title.set_label(item.get('title','Your space to focus'))
        self.subtitle.set_label(item.get('subtitle','Music and app activities appear here'))
        fraction = item.get('progress',-1)
        self.progress.set_visible(fraction>=0)
        if fraction>=0:
            self.progress.set_fraction(fraction)
        if kind == 'media':
            for method,ability in [('Previous','previous'),('PlayPause','play'),('Next','next')]:
                self.buttons[method].set_sensitive(item[ability])
            playing = item['status']=='Playing'
            self.buttons['PlayPause'].set_icon_name('media-playback-pause-symbolic' if playing else 'media-playback-start-symbolic')
            self.buttons['PlayPause'].set_tooltip_text('Pause' if playing else 'Play')
        url = item.get('artwork','') if kind=='media' and desk.preferences.get_boolean('productivity-artwork') else ''
        desk.artwork.set(url)
        if url and desk.artwork.path:
            self.art.set_from_gicon(Gio.FileIcon.new(Gio.File.new_for_path(desk.artwork.path)))
        else:
            self.art.set_from_icon_name(item.get('icon','audio-x-generic-symbolic'))

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.sync_banners()
        self.notifications.close()
        if self.hide_timer:
            GLib.source_remove(self.hide_timer)
            self.hide_timer = 0
        self.window.destroy()
        self.edge.destroy()

    def sync_banners(self):
        self.desktop.focus.set_interacting(any(not bar.closed and bar.expanded and bar.window.get_visible()
            for bar in self.desktop.productivity_views))
