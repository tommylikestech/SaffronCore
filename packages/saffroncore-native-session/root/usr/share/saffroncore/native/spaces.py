"""SaffronCore's workspace/window navigator over the compositor IPC contract."""
import gi
gi.require_version('Gtk','4.0')
gi.require_version('Gtk4LayerShell','1.0')
from gi.repository import Gdk, Gio, Gtk, Pango
from gi.repository import Gtk4LayerShell as Layer
from app_info import lookup as lookup_app

class Spaces:
    def __init__(self, desktop):
        self.desktop = desktop
        self.window = None
        self.output = None
        self.loading = False
        self.refresh_again = False

    def toggle(self):
        if self.window:
            self.hide()
        else:
            self.desktop.hide_library()
            self.desktop.compositor.call('window-rules/get-focused-output',done=self.show)

    def show(self, output):
        output = output.get('info') if isinstance(output,dict) else None
        if self.window or not output:
            return
        self.output = output
        monitors = self.desktop.monitors
        monitor = next((m for m in monitors if m.get_connector() == output.get('name')),monitors.get_item(0))
        if not monitor:
            return
        window = self.desktop.surface(monitor,'spaces',Layer.Layer.OVERLAY,
            [Layer.Edge.TOP,Layer.Edge.BOTTOM,Layer.Edge.LEFT,Layer.Edge.RIGHT],Layer.KeyboardMode.EXCLUSIVE)
        self.window = window
        for bar in self.desktop.productivity_views:
            bar.hide()
        overlay = Gtk.Overlay()
        away = Gtk.Button(css_classes=['library-backdrop'])
        away.connect('clicked',lambda *_:self.hide())
        overlay.set_child(away)
        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=18,
            halign=Gtk.Align.CENTER,valign=Gtk.Align.CENTER,css_classes=['library-card'])
        rect = monitor.get_geometry()
        self.columns = 4 if rect.width >= 1150 else 2
        panel.set_size_request(min(1080,max(560,rect.width-100)),-1)
        header = Gtk.Box(spacing=12)
        logo = Gtk.Image.new_from_icon_name('saffroncore')
        logo.set_pixel_size(28)
        header.append(logo)
        header.append(Gtk.Label(label='Spaces',xalign=0,hexpand=True,css_classes=['title']))
        apps = Gtk.Button(label='Your apps')
        apps.connect('clicked',lambda *_:(self.hide(),self.desktop.toggle_library()))
        header.append(apps)
        close = Gtk.Button(icon_name='window-close-symbolic',tooltip_text='Close Spaces')
        close.connect('clicked',lambda *_:self.hide())
        header.append(close)
        panel.append(header)
        self.search = Gtk.SearchEntry(placeholder_text='Find an open window')
        self.search.connect('search-changed',lambda *_:self.render())
        panel.append(self.search)
        self.grid = Gtk.Grid(column_spacing=12,row_spacing=12,column_homogeneous=True)
        panel.append(self.grid)
        panel.append(Gtk.Label(label='1–4 to switch spaces · Ctrl Super ← / → on the desktop',css_classes=['caption']))
        overlay.add_overlay(panel)
        window.set_child(overlay)
        keys = Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keys.connect('key-pressed',self.key)
        window.add_controller(keys)
        self.render()
        window.present()
        self.refresh()

    def key(self,_controller,key,_code,state):
        if key == Gdk.KEY_Escape:
            self.hide()
            return True
        focus = self.window.get_focus() if self.window else None
        searching = focus and (focus is self.search or focus.is_ancestor(self.search))
        if Gdk.KEY_1 <= key <= Gdk.KEY_4 and not searching and self.output:
            self.switch(key-Gdk.KEY_1)
            return True
        return False

    def refresh(self):
        if not self.window:
            return
        if self.loading:
            self.refresh_again = True
            return
        self.loading = True
        def received(outputs):
            self.loading = False
            if not self.window:
                return
            output = next((o for o in outputs if o['id'] == self.output['id']),None)
            if output is None:
                self.hide()
                return
            self.output = output
            self.render()
            if self.refresh_again:
                self.refresh_again = False
                self.refresh()
        if not self.desktop.compositor.call('window-rules/list-outputs',done=received):
            self.loading = False

    def render(self):
        if not self.window:
            return
        while self.grid.get_first_child():
            self.grid.remove(self.grid.get_first_child())
        output = self.output
        workspace = output['workspace']
        width = max(1,output['geometry']['width'])
        count = min(16,workspace['grid_width'])
        words = self.search.get_text().casefold().split()
        views = [v for v in self.desktop.views if v.get('output-id') == output['id'] and
                 all(w in (v.get('title','')+' '+v.get('app-id','')).casefold() for w in words)]
        for index in range(count):
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8,css_classes=['space-card'])
            current = index == workspace['x']
            if current:
                card.add_css_class('current')
            select = Gtk.Button(label=f'Space {index+1}'+(' · Current' if current else ''))
            select.connect('clicked',lambda _b,i=index:self.switch(i))
            card.append(select)
            listing = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6)
            scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,
                min_content_height=180,max_content_height=260,propagate_natural_height=True)
            scroll.set_child(listing)
            card.append(scroll)
            found = 0
            for view in views:
                geometry = view.get('geometry',{})
                center = geometry.get('x',0)+geometry.get('width',1)/2
                location = max(0,min(count-1,int(center//width)+workspace['x']))
                if location != index and not view.get('sticky'):
                    continue
                found += 1
                tile = Gtk.Button(tooltip_text=view.get('title',''))
                row = Gtk.Box(spacing=8)
                app = lookup_app(view.get('app-id',''))
                icon = Gtk.Image.new_from_gicon(app.get_icon()) if app and app.get_icon() else Gtk.Image.new_from_icon_name('application-x-executable')
                icon.set_pixel_size(24)
                row.append(icon)
                row.append(Gtk.Label(label=view.get('title') or view.get('app-id') or 'Window',
                    xalign=0,hexpand=True,max_width_chars=20,ellipsize=Pango.EllipsizeMode.END))
                tile.set_child(row)
                tile.connect('clicked',lambda _b,v=view:self.focus(v))
                listing.append(tile)
            if not found:
                listing.append(Gtk.Label(label='No matching windows' if words else 'Empty space',
                    wrap=True,css_classes=['caption']))
            self.grid.attach(card,index%self.columns,index//self.columns,1,1)

    def switch(self,index):
        if not self.output or index >= self.output['workspace']['grid_width']:
            return
        data={'output-id':self.output['id'],'x':index,'y':self.output['workspace']['y']}
        self.hide()
        self.desktop.compositor.call('vswitch/set-workspace',data)

    def focus(self,view):
        self.hide()
        self.desktop.compositor.call('window-rules/focus-view',{'id':view['id']})

    def hide(self):
        if self.window:
            self.window.destroy()
            self.window = None
            self.desktop.layout_productivity()
        self.refresh_again = False
