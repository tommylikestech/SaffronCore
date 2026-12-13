"""Bluetooth inside SaffronCore Home. Original code, GPL-3.0-or-later, 2026."""
from gi.repository import Adw, Gtk, Gio
from bluetooth import Bluetooth, ADAPTER, DEVICE, text


class BluetoothDialog(Adw.Dialog):
    def __init__(self):
        super().__init__(title='Bluetooth',content_width=600,content_height=650)
        self.add_css_class('native-device-settings')
        self.closed = self.updating = False
        self.bluetooth = None
        self.paths = []; self.adapter_names = []; self.rows = {}; self.row_signatures = {}
        self.confirmation = self.pairing_prompt = self.code_entry = None
        self.connect('closed',lambda *_:self.cleanup())
        toolbar=Adw.ToolbarView();self.set_child(toolbar)
        header=Adw.HeaderBar();toolbar.add_top_bar(header)
        refresh=Gtk.Button(icon_name='view-refresh-symbolic',tooltip_text='Refresh Bluetooth devices')
        refresh.connect('clicked',lambda *_:self.refresh());header.pack_end(refresh)
        self.error=Adw.Banner(title='',revealed=False);toolbar.add_top_bar(self.error)
        page=Adw.PreferencesPage();toolbar.set_content(page)
        radio=Adw.PreferencesGroup();page.add(radio)
        self.power=Adw.SwitchRow(title='Bluetooth',use_markup=False)
        self.power.connect('notify::active',self.power_changed);radio.add(self.power)
        self.adapter=Adw.ComboRow(title='Adapter',use_markup=False)
        self.adapter.connect('notify::selected',lambda *_:self.render() if not self.updating else None);radio.add(self.adapter)
        self.status=Adw.ActionRow(title='Reading Bluetooth information…',use_markup=False)
        self.status.set_subtitle_lines(3);radio.add(self.status)
        self.cancel=Gtk.Button(label='Cancel',valign=Gtk.Align.CENTER,visible=False)
        self.cancel.connect('clicked',lambda *_:self.bluetooth.cancel_operation());self.status.add_suffix(self.cancel)
        search_group=Adw.PreferencesGroup(title='Devices',description='Put a new device in pairing mode, then search. Searching stops after 30 seconds.')
        page.add(search_group)
        self.scan=Gtk.Button(label='Search for devices',halign=Gtk.Align.START)
        self.scan.connect('clicked',self.scan_clicked);search_group.add(self.scan)
        device_group=Adw.PreferencesGroup();page.add(device_group)
        self.devices=Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE,css_classes=['boxed-list']);device_group.add(self.devices)
        self.empty=Adw.ActionRow(title='No devices to show',use_markup=False);self.devices.append(self.empty)
        note=Gtk.Label(label='Approve pairing only with a device you recognize. Pairing codes are never saved by Home. '
            'Automatic reconnection is an explicit choice for each paired device.',wrap=True,xalign=0,css_classes=['caption'])
        notes=Adw.PreferencesGroup();notes.add(note);page.add(notes)
        self.bluetooth=Bluetooth(self.render,self.prompt,self.dismiss_pairing)
        self.render()

    def current_path(self):
        index=self.adapter.get_selected()
        return self.paths[index] if index<len(self.paths) else ''

    def refresh(self):
        if self.bluetooth and not self.closed:
            self.bluetooth.error='';self.bluetooth.refresh();self.render()

    def power_changed(self,row,_property):
        if not self.updating and self.bluetooth:
            self.bluetooth.set_property(self.current_path(),ADAPTER,'Powered',row.get_active())

    def scan_clicked(self,*_):
        model=self.bluetooth
        if model.scan_path or model.scan_pending:model.stop_scan()
        else:model.scan(self.current_path())

    def render(self):
        if self.closed or self.updating or self.bluetooth is None:return
        self.updating=True
        try:
            model=self.bluetooth;adapters=model.adapters();previous=self.current_path()
            paths=[path for path,_ in adapters]
            names=[text(properties.get('Alias') or properties.get('Address') or 'Bluetooth adapter') for _,properties in adapters]
            if paths!=self.paths or names!=self.adapter_names:
                self.paths=paths;self.adapter_names=names;self.adapter.set_model(Gtk.StringList.new(names))
                self.adapter.set_selected(paths.index(previous) if previous in paths else (0 if paths else Gtk.INVALID_LIST_POSITION))
            self.adapter.set_visible(len(paths)>1)
            path=self.current_path();properties=model.find(path,ADAPTER) or {}
            busy=model.operation is not None
            self.adapter.set_sensitive(not busy and not model.scan_path and not model.scan_pending)
            self.power.set_active(bool(properties.get('Powered')))
            self.power.set_sensitive(model.available and 'Powered' in properties and not busy)
            self.power.set_subtitle(('Connect paired devices or search for a new one.' if properties.get('Powered')
                else 'Turn on Bluetooth to connect nearby devices.') if path else 'No Bluetooth adapter detected')
            self.error.set_title(model.error or ('Only the first 128 Bluetooth objects can be shown.' if model.limited else ''))
            self.error.set_revealed(bool(model.error or model.limited))
            scanning=bool(model.scan_path or model.scan_pending)
            if model.loading:status='Reading Bluetooth information…'
            elif not model.available:status='Bluetooth service unavailable'
            elif not path:status='No Bluetooth adapter found'
            elif busy:
                status={'Pair':'Pairing device…','Connect':'Connecting device…','Disconnect':'Disconnecting device…',
                    'RemoveDevice':'Removing saved pairing…','Set':'Applying Bluetooth setting…'}.get(model.operation['kind'],'Working…')
            elif not properties.get('Powered'):status='Bluetooth is off'
            elif scanning:status='Searching for nearby devices…'
            else:status='Ready to connect'
            self.status.set_title(status)
            self.status.set_subtitle(text(properties.get('Address','')))
            self.cancel.set_visible(bool(busy and model.operation['kind'] in ('Pair','Connect')))
            self.scan.set_label('Stop searching' if scanning else 'Search for devices')
            self.scan.set_sensitive(model.available and bool(properties.get('Powered')) and not busy
                and (not model.scan_request or scanning))
            devices=sorted(model.devices(path),key=lambda item:(not item[1].get('Paired'),text(item[1].get('Alias')).casefold(),item[0]))
            present={device_path for device_path,_ in devices}
            for removed in self.rows.keys()-present:
                self.devices.remove(self.rows.pop(removed));self.row_signatures.pop(removed,None)
            self.empty.set_visible(not devices)
            self.empty.set_subtitle('Search with Bluetooth on to find a device.' if path else 'Connect a supported Bluetooth adapter.')
            for index,(device_path,device) in enumerate(devices,1):
                signature=(tuple(sorted(device.items())),busy,bool(properties.get('Powered')),model.agent_ready)
                if self.row_signatures.get(device_path)==signature:
                    row=self.rows[device_path]
                    if row.get_index()!=index:self.devices.remove(row);self.devices.insert(row,index)
                    continue
                if device_path in self.rows:self.devices.remove(self.rows.pop(device_path))
                row=self.device_row(device_path,device,not busy and bool(properties.get('Powered')))
                self.rows[device_path]=row;self.row_signatures[device_path]=signature;self.devices.insert(row,index)
        finally:self.updating=False

    def device_row(self,path,device,usable):
        name=text(device.get('Alias') or device.get('Address') or 'Bluetooth device')
        status='Blocked' if device.get('Blocked') else 'Connected' if device.get('Connected') else 'Paired' if device.get('Paired') else 'Available to pair'
        battery=device.get('Percentage')
        if type(battery) is int and 0<=battery<=100:status+=f' · {battery}% battery'
        row=Adw.ActionRow(title=name,subtitle=status+' · '+text(device.get('Address','')),use_markup=False)
        row.set_title_lines(2);row.set_subtitle_lines(2)
        icons={'audio-headset':'audio-headphones-symbolic','audio-headphones':'audio-headphones-symbolic',
            'input-keyboard':'input-keyboard-symbolic','input-mouse':'input-mouse-symbolic','phone':'phone-symbolic','computer':'computer-symbolic'}
        row.add_prefix(Gtk.Image.new_from_icon_name(icons.get(device.get('Icon'),'bluetooth-symbolic')))
        method='Disconnect' if device.get('Connected') else 'Connect' if device.get('Paired') else 'Pair'
        action=Gtk.Button(label=method,valign=Gtk.Align.CENTER)
        action.set_sensitive(usable and not device.get('Blocked') and (method=='Disconnect' or self.bluetooth.agent_ready))
        action.connect('clicked',lambda *_:self.bluetooth.device_action(path,method));row.add_suffix(action)
        if device.get('Paired') or device.get('Blocked'):
            options=Gtk.MenuButton(icon_name='view-more-symbolic',tooltip_text='Options for '+name,valign=Gtk.Align.CENTER)
            popover=Gtk.Popover();options.set_popover(popover)
            box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8);popover.set_child(box)
            trust=Gtk.CheckButton(label='Allow automatic reconnection',active=bool(device.get('Trusted')))
            trust.set_sensitive(usable);trust.connect('toggled',lambda button:self.bluetooth.set_property(path,DEVICE,'Trusted',button.get_active()))
            box.append(trust)
            blocked=Gtk.CheckButton(label='Block this device',active=bool(device.get('Blocked')))
            blocked.set_sensitive(usable);blocked.connect('toggled',lambda button:self.bluetooth.set_property(path,DEVICE,'Blocked',button.get_active()))
            box.append(blocked)
            forget=Gtk.Button(label='Forget device…',sensitive=usable)
            forget.connect('clicked',lambda *_:(popover.popdown(),self.forget(path,name)));box.append(forget)
            row.add_suffix(options)
        return row

    def forget(self,path,name):
        if self.confirmation:return
        adapter=self.current_path()
        dialog=Adw.AlertDialog(heading='Forget this device?',body=f'{name}\nYou will need to pair it again before reconnecting.')
        dialog.set_heading_use_markup(False);dialog.set_body_use_markup(False)
        dialog.add_response('cancel','Cancel');dialog.add_response('forget','Forget device')
        dialog.set_response_appearance('forget',Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response('cancel');dialog.set_close_response('cancel');self.confirmation=dialog
        def response(_dialog,result):
            self.confirmation=None
            if result=='forget' and not self.closed:self.bluetooth.forget(adapter,path)
        dialog.connect('response',response);dialog.present(self)

    def prompt(self,method,path,values,respond):
        self.dismiss_pairing()
        device=self.bluetooth.find(path,DEVICE) or {}
        name=text(device.get('Alias') or 'Bluetooth device');address=text(device.get('Address',''))
        entry=None
        if method=='RequestConfirmation':
            heading='Do the pairing codes match?';detail=f'{int(values[0]):06d}\nCompare this code with the one on your device.'
        elif method in ('DisplayPinCode','DisplayPasskey'):
            heading='Enter this code on your device'
            code=text(values[0],16) if method=='DisplayPinCode' else f'{int(values[0]):06d}'
            detail=code+'\nType the code on your device, then press Enter there.'
            if method=='DisplayPasskey':detail+=f'\n{min(6,int(values[1]))} of 6 digits entered'
        elif method in ('RequestPinCode','RequestPasskey'):
            heading='Enter the pairing code';detail='Use the code shown on your device or supplied with it.'
            entry=Gtk.PasswordEntry(show_peek_icon=True,placeholder_text='Pairing code')
            entry.update_property([Gtk.AccessibleProperty.LABEL],['Bluetooth pairing code'])
        elif method=='AuthorizeService':
            heading='Allow this Bluetooth connection?';detail='Requested service: '+text(values[0],64)+'\nThis does not permanently trust the device.'
        else:heading='Pair with this device?';detail='Continue only if you started pairing with this device.'
        dialog=Adw.AlertDialog(heading=heading,body=f'{name}\n{address}\n\n{detail}')
        dialog.set_heading_use_markup(False);dialog.set_body_use_markup(False)
        dialog.add_response('cancel','Cancel');dialog.set_default_response('cancel');dialog.set_close_response('cancel')
        if respond:
            dialog.add_response('approve','Pair' if method!='AuthorizeService' else 'Allow')
            dialog.set_response_appearance('approve',Adw.ResponseAppearance.SUGGESTED)
        if entry:
            dialog.set_extra_child(entry)
            def valid(*_):
                value=entry.get_text()
                allowed=bool(value) and (len(value)<=6 and value.isascii() and value.isdigit() if method=='RequestPasskey'
                    else len(value)<=16 and all(32<=ord(c)<=126 for c in value))
                dialog.set_response_enabled('approve',allowed)
            entry.connect('changed',valid);valid()
        self.pairing_prompt=dialog;self.code_entry=entry
        def response(_dialog,result):
            if self.pairing_prompt is not dialog:return
            self.pairing_prompt=None;self.code_entry=None
            code=entry.get_text() if entry else None
            if entry:entry.set_text('')
            if respond:respond(result=='approve',code)
            if result!='approve' and not self.closed:self.bluetooth.cancel_operation()
        dialog.connect('response',response);dialog.present(self)

    def dismiss_pairing(self):
        dialog=self.pairing_prompt;self.pairing_prompt=None
        if self.code_entry:self.code_entry.set_text('');self.code_entry=None
        if dialog:dialog.close()

    def cleanup(self):
        if self.closed:return
        self.closed=True;self.dismiss_pairing()
        if self.confirmation:self.confirmation.close();self.confirmation=None
        if self.bluetooth:
            application=Gio.Application.get_default()
            if application:application.hold()
            self.bluetooth.close(application.release if application else None)
