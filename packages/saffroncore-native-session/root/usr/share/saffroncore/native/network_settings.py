"""Native Ethernet controls in Home; advanced editing stays available separately."""
from gi.repository import Adw, Gtk
from network import Network


class NetworkDialog(Adw.Dialog):
    def __init__(self, open_advanced):
        super().__init__(title='Network & VPN', content_width=580, content_height=650)
        self.add_css_class('native-device-settings')
        self.closed = self.updating = False
        self.network = None
        self.device_paths = []
        self.profile_paths = []
        self.confirmation = None
        self.connect('closed', lambda *_: self.cleanup())
        toolbar = Adw.ToolbarView()
        self.set_child(toolbar)
        header = Adw.HeaderBar()
        refresh = Gtk.Button(icon_name='view-refresh-symbolic', tooltip_text='Refresh network information')
        refresh.connect('clicked', lambda *_: self.refresh())
        header.pack_end(refresh)
        toolbar.add_top_bar(header)
        self.error = Adw.Banner(title='', revealed=False)
        toolbar.add_top_bar(self.error)
        page = Adw.PreferencesPage()
        toolbar.set_content(page)
        group = Adw.PreferencesGroup(title='Ethernet')
        page.add(group)
        self.device = Adw.ComboRow(title='Adapter', use_markup=False)
        self.device.connect('notify::selected', lambda *_: self.render() if not self.updating else None)
        group.add(self.device)
        self.status = Adw.ActionRow(title='Reading network information…', use_markup=False)
        self.status.set_subtitle_lines(3)
        self.status.add_prefix(Gtk.Image.new_from_icon_name('network-wired-symbolic'))
        group.add(self.status)
        self.profile = Adw.ComboRow(title='Saved connection', use_markup=False)
        self.profile.connect('notify::selected', lambda *_: self.render() if not self.updating else None)
        group.add(self.profile)
        self.action_row = Adw.ActionRow(title='Connection', use_markup=False)
        self.action_row.set_subtitle_lines(3)
        self.action = Gtk.Button(label='Connect', valign=Gtk.Align.CENTER)
        self.action.connect('clicked', self.act)
        self.action_row.add_suffix(self.action)
        group.add(self.action_row)
        self.details = Adw.PreferencesGroup(title='Connection details')
        page.add(self.details)
        self.rows = {}
        for key, title in (('ipv4', 'IPv4 addresses'), ('ipv6', 'IPv6 addresses'),
                           ('gateway', 'Gateway'), ('dns', 'DNS servers'),
                           ('mac', 'Hardware address'), ('speed', 'Link speed')):
            row = Adw.ActionRow(title=title, use_markup=False, subtitle_selectable=True)
            row.set_subtitle_lines(0)
            self.details.add(row)
            self.rows[key] = row
        advanced = Adw.PreferencesGroup(title='More network settings')
        page.add(advanced)
        row = Adw.ActionRow(title='Edit connections & VPN',
            subtitle='Advanced settings in the NetworkManager connection editor.',
            use_markup=False, activatable=True)
        row.set_subtitle_lines(3)
        row.add_suffix(Gtk.Image.new_from_icon_name('adw-external-link-symbolic'))
        row.connect('activated', lambda *_: open_advanced())
        advanced.add(row)
        self.limit_note = Gtk.Label(label='Only the first 32 adapters or saved connections are shown.',
                                    wrap=True, xalign=0, css_classes=['caption'], visible=False)
        advanced.add(self.limit_note)
        self.refresh()

    def current(self):
        index = self.device.get_selected()
        path = self.device_paths[index] if index < len(self.device_paths) else None
        return next((row for row in self.network.devices if row['path'] == path), None)

    def refresh(self):
        if self.closed or (self.network and self.network.operation):
            return
        if self.confirmation:
            self.confirmation.close()
            self.confirmation = None
        if self.network:
            self.network.close()
        self.network = Network(self.render)
        self.render()

    def render(self):
        if self.closed or self.updating:
            return
        self.updating = True
        try:
            model = self.network
            selected = self.device.get_selected()
            previous = self.device_paths[selected] if selected < len(self.device_paths) else None
            paths = [d['path'] for d in model.devices]
            if paths != self.device_paths:
                self.device_paths = paths
                self.device.set_model(Gtk.StringList.new([d['name'] for d in model.devices]))
                self.device.set_selected(paths.index(previous) if previous in paths else 0 if paths else Gtk.INVALID_LIST_POSITION)
            row = self.current()
            self.device.set_sensitive(bool(paths) and not model.operation)
            self.device.set_visible(len(paths) > 1)
            self.error.set_title(model.error)
            self.error.set_revealed(bool(model.error))
            self.limit_note.set_visible(model.limited)
            self.profile.set_visible(bool(row))
            self.action_row.set_visible(bool(row))
            self.details.set_visible(bool(row))
            if not row:
                self.status.set_title('Reading network information…' if model.loading else
                                      'Network service unavailable' if not model.available else 'No Ethernet adapter detected')
                self.status.set_subtitle('' if model.loading else 'Try Refresh after connecting an adapter or restoring the network service.')
                return
            self.status.set_title(row['status'])
            self.status.set_subtitle(row['name'] + (' · ' + row['active_name'] if row['active_name'] else ''))
            profiles = row['profiles']
            profile_paths = [p['path'] for p in profiles]
            old_index = self.profile.get_selected()
            old_path = self.profile_paths[old_index] if old_index < len(self.profile_paths) else None
            titles = [p['name'] for p in profiles]
            current_titles = [self.profile.get_model().get_string(i) for i in range(self.profile.get_model().get_n_items())] if self.profile.get_model() else []
            if profile_paths != self.profile_paths or titles != current_titles:
                self.profile_paths = profile_paths
                self.profile.set_model(Gtk.StringList.new(titles))
                active = next((i for i,p in enumerate(profiles) if p['uuid'] == row['active']), 0)
                self.profile.set_selected(profile_paths.index(old_path) if old_path in profile_paths else active if profiles else Gtk.INVALID_LIST_POSITION)
            self.profile.set_sensitive(bool(profiles) and not row['active'] and not model.operation)
            index = self.profile.get_selected()
            profile = profiles[index] if index < len(profiles) else None
            self.action.set_label('Disconnect…' if row['active'] else 'Connect')
            busy = bool(model.operation)
            self.action.set_sensitive(not busy and row['managed'] and bool(row['active'] or
                (profile and not profile['requires_auth'] and row['carrier'])))
            note = ('Waiting for NetworkManager…' if busy else
                    'Disconnecting pauses network access on this adapter.' if row['active'] else
                    'This connection needs enterprise authentication. Use the connection editor below.' if profile and profile['requires_auth'] else
                    'Create a connection in the connection editor below.' if not profile else
                    'Connect a network cable to use this adapter.' if not row['carrier'] else
                    'Uses your saved connection without changing its settings.')
            self.action_row.set_subtitle(note)
            details = {'ipv4': '\n'.join(row['ipv4']['addresses']), 'ipv6': '\n'.join(row['ipv6']['addresses']),
                       'gateway': '\n'.join(filter(None, (row['ipv4']['gateway'], row['ipv6']['gateway']))),
                       'dns': '\n'.join(dict.fromkeys(row['ipv4']['dns'] + row['ipv6']['dns'])),
                       'mac': row['mac'], 'speed': f"{row['speed']} Mb/s" if row['speed'] and row['carrier'] else ''}
            for key, value in details.items():
                self.rows[key].set_subtitle(value or 'Not available')
        finally:
            self.updating = False

    def act(self, *_):
        row = self.current()
        if not row or self.network.operation:
            return
        model = self.network
        if row['active']:
            dialog = Adw.AlertDialog(heading='Disconnect Ethernet?',
                body='Downloads, calls and other online activity using this adapter will stop. It stays disconnected until you choose Connect again.')
            dialog.add_response('cancel', 'Cancel')
            dialog.add_response('disconnect', 'Disconnect')
            dialog.set_response_appearance('disconnect', Adw.ResponseAppearance.DESTRUCTIVE)
            dialog.set_default_response('cancel')
            dialog.set_close_response('cancel')
            path, uuid = row['path'], row['active']
            self.confirmation = dialog
            def response(_dialog, choice):
                self.confirmation = None
                if choice == 'disconnect' and not self.closed and model is self.network:
                    if not model.disconnect(path, uuid):
                        model.error = 'The connection changed. Check its current status before trying again.'
                        self.render()
            dialog.connect('response', response)
            dialog.present(self)
        else:
            index = self.profile.get_selected()
            if index < len(self.profile_paths) and not model.connect(row['path'], self.profile_paths[index]):
                model.error = 'The adapter or saved connection changed. Check its current status before trying again.'
                self.render()

    def cleanup(self):
        if self.closed:
            return
        self.closed = True
        if self.confirmation:
            self.confirmation.close()
            self.confirmation = None
        if self.network:
            self.network.close()
