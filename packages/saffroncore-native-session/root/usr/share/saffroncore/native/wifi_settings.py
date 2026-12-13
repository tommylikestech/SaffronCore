"""Wi-Fi settings inside the existing Home application.

GPL-3.0-or-later, SaffronCore Project 2026.
"""
from gi.repository import Adw, Gtk
from wifi import Wifi, NM


class WifiDialog(Adw.Dialog):
    def __init__(self, open_advanced):
        super().__init__(title='Wi-Fi', content_width=600, content_height=680)
        self.add_css_class('native-device-settings')
        self.closed = self.updating = False
        self.wifi = None
        self.device_paths = []
        self.rows = {}
        self.row_order = []
        self.confirmation = None
        self.scanned = set()
        self.connect('closed', lambda *_: self.cleanup())
        toolbar = Adw.ToolbarView()
        self.set_child(toolbar)
        header = Adw.HeaderBar()
        self.scan = Gtk.Button(icon_name='view-refresh-symbolic', tooltip_text='Scan for Wi-Fi networks')
        self.scan.connect('clicked', lambda *_: self.scan_now())
        header.pack_end(self.scan)
        toolbar.add_top_bar(header)
        self.error = Adw.Banner(title='', revealed=False)
        toolbar.add_top_bar(self.error)
        page = Adw.PreferencesPage()
        toolbar.set_content(page)
        radio = Adw.PreferencesGroup()
        page.add(radio)
        self.enabled = Adw.SwitchRow(title='Wi-Fi', use_markup=False)
        self.enabled.connect('notify::active', self.toggle)
        radio.add(self.enabled)
        self.device = Adw.ComboRow(title='Adapter', use_markup=False)
        self.device.connect('notify::selected', lambda *_: self.render() if not self.updating else None)
        radio.add(self.device)
        self.status = Adw.ActionRow(title='Reading Wi-Fi information…', use_markup=False)
        self.status.set_subtitle_lines(3)
        self.status.add_prefix(Gtk.Image.new_from_icon_name('network-wireless-symbolic'))
        self.cancel = Gtk.Button(label='Cancel connection', valign=Gtk.Align.CENTER, visible=False)
        self.cancel.connect('clicked', self.cancel_connection)
        self.status.add_suffix(self.cancel)
        radio.add(self.status)
        self.search = Gtk.SearchEntry(placeholder_text='Find a network', search_delay=100)
        self.search.connect('search-changed', lambda *_: self.filter())
        self.search.connect('stop-search', lambda *_: self.search.set_text(''))
        search_group = Adw.PreferencesGroup()
        search_group.add(self.search)
        page.add(search_group)
        self.networks = Adw.PreferencesGroup(title='Nearby networks')
        page.add(self.networks)
        self.empty = Adw.ActionRow(title='No networks to show', use_markup=False)
        self.networks.add(self.empty)
        more = Adw.PreferencesGroup(title='More Wi-Fi settings')
        page.add(more)
        advanced = Adw.ActionRow(title='Saved connections & advanced settings',
            subtitle='Hidden networks, enterprise setup and additional profiles in the NetworkManager connection editor.',
            use_markup=False, activatable=True)
        advanced.set_subtitle_lines(3)
        advanced.add_suffix(Gtk.Image.new_from_icon_name('adw-external-link-symbolic'))
        advanced.connect('activated', lambda *_: open_advanced())
        more.add(advanced)
        self.note = Gtk.Label(label='Passwords are handled by the network password service and your login keyring. '
                             'A connection already started can continue after you close Home.',
                             wrap=True, xalign=0, css_classes=['caption'])
        more.add(self.note)
        self.wifi = Wifi(self.render)
        self.render()

    def current(self):
        index = self.device.get_selected()
        path = self.device_paths[index] if index < len(self.device_paths) else None
        return next((r for r in self.wifi.devices if r['path'] == path), None)

    def render(self):
        if self.closed or self.updating or self.wifi is None:
            return
        self.updating = True
        auto_scan = None
        try:
            model = self.wifi
            old = self.current()
            paths = [r['path'] for r in model.devices]
            if paths != self.device_paths:
                self.device_paths = paths
                self.device.set_model(Gtk.StringList.new([r['name'] for r in model.devices]))
                self.device.set_selected(paths.index(old['path']) if old and old['path'] in paths else 0 if paths else Gtk.INVALID_LIST_POSITION)
            row = self.current()
            busy = model.operation is not None
            self.device.set_visible(len(paths) > 1)
            self.device.set_sensitive(not busy)
            self.enabled.set_active(model.enabled)
            self.enabled.set_sensitive(bool(row and model.available and model.hardware_enabled and not busy))
            self.enabled.set_subtitle('Blocked by a hardware switch or airplane mode' if row and not model.hardware_enabled else '')
            self.error.set_title(model.error)
            self.error.set_revealed(bool(model.error))
            usable = bool(row and row['managed'] and model.enabled and model.hardware_enabled)
            self.scan.set_sensitive(usable and not busy)
            if model.loading:
                title, detail = 'Reading Wi-Fi information…', ''
            elif not model.available:
                title, detail = 'Network service unavailable', 'Restore NetworkManager, or close and reopen this panel to retry.'
            elif not row:
                title, detail = 'No Wi-Fi adapter detected', 'Connect a supported wireless adapter to see nearby networks.'
            elif not row['managed']:
                title, detail = 'Adapter is not managed by NetworkManager', row['name']
            elif not model.hardware_enabled:
                title, detail = 'Wi-Fi is blocked', 'Check the device’s wireless switch or airplane-mode setting.'
            elif not model.enabled:
                title, detail = 'Wi-Fi is off', 'Turn it on to find nearby networks.'
            elif row['connected']:
                title, detail = row['active_name'] or 'Connected', 'Connected · '+row['name']
            elif busy and model.operation['kind'] == 'connect':
                title, detail = 'Connecting…', 'Complete the network password prompt if one appears.'
            else:
                title, detail = 'Choose a network', row['name']
            if usable and not model.agent:
                detail += ' · Waiting for the network password service. If it does not return, sign out and back in.'
            self.status.set_title(title)
            self.status.set_subtitle(detail)
            connecting = bool(row and row['active'] and NM.DeviceState.PREPARE <= row['state'] <= NM.DeviceState.SECONDARIES)
            self.cancel.set_visible(connecting)
            self.cancel.set_sensitive(not busy or model.operation['kind'] == 'connect')
            items = row['networks'] if usable else []
            order = [(row['path'], item['key']) for item in items]
            if order != self.row_order:
                for widgets in self.rows.values():
                    self.networks.remove(widgets['row'])
                self.rows.clear()
                self.row_order = order
                for path, key in order:
                    entry = Adw.ActionRow(use_markup=False, activatable=True)
                    entry.set_title_lines(2)
                    entry.set_subtitle_lines(2)
                    icon = Gtk.Image()
                    entry.add_prefix(icon)
                    button = Gtk.Button(valign=Gtk.Align.CENTER)
                    button.connect('clicked', lambda *_args, p=path, k=key: self.activate(p, k))
                    entry.add_suffix(button)
                    entry.connect('activated', lambda *_args, p=path, k=key: self.details(p, k))
                    self.networks.add(entry)
                    self.rows[(path,key)] = {'row':entry, 'icon':icon, 'button':button}
            for item in items:
                widgets = self.rows[(row['path'],item['key'])]
                widgets['row'].set_title(item['name'])
                words = [item['security'], str(item['strength'])+'% signal']
                if item['active']:
                    words.insert(0, 'Connected' if row['connected'] else 'Connecting')
                elif item['profiles']:
                    words.insert(0, 'Saved')
                widgets['row'].set_subtitle(' · '.join(words))
                level = 'excellent' if item['strength'] >= 75 else 'good' if item['strength'] >= 50 else 'ok' if item['strength'] >= 25 else 'weak'
                widgets['icon'].set_from_icon_name('network-wireless-signal-'+level+'-symbolic')
                supported = bool(item['profile'] or item['kind'] not in ('enterprise','unsupported'))
                widgets['button'].set_label('Disconnect…' if item['active'] else 'Connect' if supported else 'Set up…')
                widgets['button'].set_sensitive(not busy and (bool(item['profile']) or model.agent or item['active'] or
                                                             item['kind'] not in ('sae','wpa-psk')))
            self.search.set_sensitive(bool(items))
            self.networks.set_description('Showing the first 128 access points or saved profiles per adapter.' if model.limited else None)
            self.empty.set_title('Wi-Fi is off' if row and not model.enabled else 'No nearby networks' if usable else 'No networks to show')
            self.empty.set_subtitle('Use Scan to refresh the list.' if usable else '')
            self.filter()
            if usable and row['path'] not in self.scanned and not busy:
                self.scanned.add(row['path'])
                auto_scan = row['path']
        finally:
            self.updating = False
        if auto_scan:
            # Let _begin render its busy state after this guarded render ends.
            self.wifi.scan(auto_scan)

    def filter(self):
        query = self.search.get_text().strip().casefold()
        visible = 0
        for widgets in self.rows.values():
            match = query in widgets['row'].get_title().casefold()
            widgets['row'].set_visible(match)
            visible += match
        self.empty.set_visible(not visible)
        if query and self.rows and not visible:
            self.empty.set_title('No matching networks')
            self.empty.set_subtitle('Try another name or clear the search.')

    def scan_now(self):
        row = self.current()
        if row:
            self.wifi.scan(row['path'])

    def toggle(self, *_):
        if self.updating or not self.wifi:
            return
        enabled = self.enabled.get_active()
        if not enabled:
            self.confirm('Turn off Wi-Fi?', 'Wireless downloads, calls and other network activity will stop.',
                         'Turn off', lambda: self.wifi.set_enabled(False), destructive=True)
            self.updating = True
            self.enabled.set_active(self.wifi.enabled)
            self.updating = False
        else:
            self.wifi.set_enabled(True)

    def find(self, path, key):
        row = next((r for r in self.wifi.devices if r['path'] == path), None)
        return row, next((a for a in row['networks'] if a['key'] == key), None) if row else None

    def confirm(self, heading, body, label, action, destructive=False):
        if self.confirmation:
            return
        dialog = Adw.AlertDialog(heading=heading, body=body)
        dialog.add_response('cancel', 'Cancel')
        dialog.add_response('apply', label)
        dialog.set_default_response('cancel')
        dialog.set_close_response('cancel')
        dialog.set_response_appearance('apply', Adw.ResponseAppearance.DESTRUCTIVE if destructive else Adw.ResponseAppearance.SUGGESTED)
        self.confirmation = dialog
        def response(_dialog, choice):
            self.confirmation = None
            if choice == 'apply' and not self.closed and not action():
                self.wifi.error = 'The network changed. Check its current status before trying again.'
                self.render()
        dialog.connect('response', response)
        dialog.present(self)

    def activate(self, path, key):
        row, item = self.find(path, key)
        if not item or self.wifi.operation:
            return
        if item['active']:
            expected = row['active']
            self.confirm('Disconnect from '+item['name']+'?', 'Network activity using this adapter will stop.',
                         'Disconnect', lambda: self.wifi.disconnect(path, expected), destructive=True)
        elif item['profile']:
            if not self.wifi.connect(path, key, item['profile']):
                self.wifi.error = 'The saved connection changed. Refresh and try again.'
                self.render()
        elif item['kind'] in ('enterprise', 'unsupported'):
            self.details(path, key)
        else:
            body = ('This network is unencrypted. Your connection will be saved for your account.' if item['kind'] == 'open' else
                    'This network encrypts the wireless link without a password. Your connection will be saved for your account.' if item['kind'] == 'owe' else
                    'NetworkManager will ask for the password if needed and save it in your login keyring. The connection is available to your account.')
            self.confirm('Connect to '+item['name']+'?', body, 'Connect', lambda: self.wifi.connect(path, key, ''))

    def cancel_connection(self, *_):
        row = self.current()
        if row and row['active']:
            self.wifi.disconnect(row['path'], row['active'])

    def details(self, path, key):
        row, item = self.find(path, key)
        if not item or self.confirmation:
            return
        details = [item['security'], str(item['strength'])+'% signal · '+str(item['frequency'])+' MHz']
        if item['active']:
            details += row['ipv4']['addresses']+row['ipv6']['addresses']
        if len(item['profiles']) > 1:
            details.append('Several saved profiles match. Connect uses '+item['profiles'][0]['name']+'. Choose another in advanced settings.')
        if not item['profile'] and item['kind'] in ('enterprise','unsupported'):
            details.append('Configure this network in Saved connections & advanced settings below. Enterprise setup needs the correct identity and certificate settings.')
        dialog = Adw.AlertDialog(heading=item['name'], body='\n'.join(details))
        dialog.add_response('close', 'Close')
        dialog.set_close_response('close')
        dialog.set_default_response('close')
        profile = item['profiles'][0] if item['profiles'] else None
        if profile and not item['active']:
            dialog.add_response('forget', 'Forget…')
            dialog.set_response_appearance('forget', Adw.ResponseAppearance.DESTRUCTIVE)
        self.confirmation = dialog
        def response(_dialog, choice):
            self.confirmation = None
            if choice == 'forget' and not self.closed:
                self.confirm('Forget '+profile['name']+'?', 'Its saved connection and associated password will be removed. You can connect again later.',
                    'Forget', lambda: self.wifi.forget(path, key, profile['path'], profile['uuid']), destructive=True)
        dialog.connect('response', response)
        dialog.present(self)

    def cleanup(self):
        if self.closed:
            return
        self.closed = True
        if self.confirmation:
            self.confirmation.close()
            self.confirmation = None
        if self.wifi:
            self.wifi.close()
