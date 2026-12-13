"""Sound controls inside SaffronCore Home; no separate settings application."""
from gi.repository import Adw, GLib, Gtk, Pango
from audio import Audio


class SoundDialog(Adw.Dialog):
    def __init__(self):
        super().__init__(title='Sound', content_width=560, content_height=620)
        self.closed = self.updating = False
        self.controls = {}
        self.timers = {}
        self.connect('closed', lambda *_: self.cleanup())
        toolbar = Adw.ToolbarView()
        self.set_child(toolbar)
        header = Adw.HeaderBar()
        refresh = Gtk.Button(icon_name='view-refresh-symbolic', tooltip_text='Refresh audio devices')
        refresh.connect('clicked', lambda *_: self.audio.refresh(True))
        header.pack_end(refresh)
        toolbar.add_top_bar(header)
        self.error_banner = Adw.Banner(title='', revealed=False)
        toolbar.add_top_bar(self.error_banner)
        page = Adw.PreferencesPage()
        toolbar.set_content(page)
        for kind,title,description in (('sink','Output','Speakers, headphones and other playback devices'),
                                       ('source','Input','Your microphone or recording source')):
            group = Adw.PreferencesGroup(title=title, description=description)
            page.add(group)
            device = Adw.ComboRow(title='Device', use_markup=False)
            device.connect('notify::selected', self.device_changed, kind)
            group.add(device)
            port = Adw.ComboRow(title='Connector', use_markup=False)
            port.connect('notify::selected', self.port_changed, kind)
            group.add(port)
            volume_row = Adw.ActionRow(title='Volume', use_markup=False)
            volume_row.set_subtitle_lines(2)
            scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
            scale.set_size_request(190, -1)
            scale.set_valign(Gtk.Align.CENTER)
            scale.set_draw_value(False)
            scale.update_property([Gtk.AccessibleProperty.LABEL], [title+' volume'])
            scale.connect('value-changed', self.volume_changed, kind)
            volume_row.add_suffix(scale)
            group.add(volume_row)
            mute = Adw.SwitchRow(title='Mute' if kind=='sink' else 'Mute input', use_markup=False)
            mute.connect('notify::active', self.mute_changed, kind)
            group.add(mute)
            self.controls[kind] = {'device':device, 'port':port, 'volume':scale, 'volume_row':volume_row,
                                   'mute':mute, 'names':(), 'ids':[], 'ports':()}
        info = Adw.PreferencesGroup()
        page.add(info)
        self.status = Adw.ActionRow(title='Reading audio devices…', use_markup=False)
        self.status.set_title_lines(3)
        self.status.set_subtitle_lines(3)
        info.add(self.status)
        note = Gtk.Label(label='Device controls affect the selected output or input. Applications may keep their own routing.',
                         wrap=True, xalign=0, css_classes=['caption'])
        note.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        note.set_margin_top(8)
        info.add(note)
        self.audio = Audio(self.render)

    def current(self, kind):
        controls = self.controls[kind]
        selected = controls['device'].get_selected()
        if selected >= len(controls['ids']):
            return None
        return next((item for item in self.audio.items[kind] if item['id']==controls['ids'][selected]), None)

    def render(self):
        if self.closed:
            return
        self.updating = True
        try:
            for kind,controls in self.controls.items():
                items = self.audio.items[kind]
                signature = tuple((item['id'],item['title']) for item in items)
                if signature != controls['names']:
                    controls['names'] = signature
                    controls['ids'] = [item['id'] for item in items]
                    controls['device'].set_model(Gtk.StringList.new([item['title'] for item in items]))
                selected = self.audio.selected(kind)
                stable = not self.audio.refreshing and not self.audio.action_busy and not self.audio.pending
                if stable:
                    controls['device'].set_selected(controls['ids'].index(selected['id']) if selected else Gtk.INVALID_LIST_POSITION)
                controls['device'].set_sensitive(self.audio.available and bool(items))
                current = self.current(kind)
                ports = tuple(current['ports']) if current else ()
                if ports != controls['ports']:
                    controls['ports'] = ports
                    controls['port'].set_model(Gtk.StringList.new([title for _,title in ports]))
                controls['device'].set_subtitle('No device available' if not items else ports[0][1] if len(ports)==1 else '')
                controls['port'].set_visible(len(ports)>1)
                controls['port'].set_sensitive(self.audio.available and bool(current))
                if stable and current:
                    names = [name for name,_ in ports]
                    controls['port'].set_selected(names.index(current['port']) if current['port'] in names else Gtk.INVALID_LIST_POSITION)
                for name in ('volume','mute'):
                    controls[name].set_sensitive(self.audio.available and bool(current))
                if current and stable and not self.timers.get(kind):
                    controls['volume'].set_value(min(100, current['volume']))
                    controls['volume_row'].set_subtitle(str(current['volume'])+'%')
                    controls['mute'].set_active(current['muted'])
                elif not current:
                    controls['volume_row'].set_subtitle('No device available')
            if self.audio.error:
                self.status.set_title('Check your audio devices')
                self.status.set_subtitle('Use Refresh to check the audio service again.')
            elif self.audio.action_busy:
                self.status.set_title('Applying audio settings…')
                self.status.set_subtitle('')
            elif self.audio.refreshing:
                self.status.set_title('Reading audio devices…')
                self.status.set_subtitle('')
            else:
                self.status.set_title('Sound settings are up to date')
                self.status.set_subtitle('Changes take effect immediately.')
            self.error_banner.set_title(self.audio.error)
            self.error_banner.set_revealed(bool(self.audio.error))
        finally:
            self.updating = False

    def device_changed(self, row, _property, kind):
        if self.updating:
            return
        item = self.current(kind)
        if item:
            self.audio.action(kind, 'default', item['id'])

    def port_changed(self, row, _property, kind):
        if self.updating:
            return
        item = self.current(kind)
        ports = self.controls[kind]['ports']
        selected = row.get_selected()
        if item and selected < len(ports):
            self.audio.action(kind, 'port', item['id'], ports[selected][0])

    def volume_changed(self, scale, kind):
        if self.updating:
            return
        item = self.current(kind)
        if not item:
            return
        self.controls[kind]['volume_row'].set_subtitle(str(round(scale.get_value()))+'%')
        if self.timers.get(kind):
            GLib.source_remove(self.timers[kind])
        identifier, volume = item['id'], scale.get_value()
        def apply():
            self.timers.pop(kind, None)
            self.audio.action(kind, 'volume', identifier, volume)
            return False
        self.timers[kind] = GLib.timeout_add(120, apply)

    def mute_changed(self, switch, _property, kind):
        if self.updating:
            return
        item = self.current(kind)
        if item:
            self.audio.action(kind, 'mute', item['id'], switch.get_active())

    def cleanup(self):
        if self.closed:
            return
        self.closed = True
        for timer in self.timers.values():
            GLib.source_remove(timer)
        self.timers.clear()
        self.audio.close()
