"""Date, time and shared clock appearance inside Home.

Original SaffronCore code, GPL-3.0-or-later, 2026.
"""
from datetime import datetime
from zoneinfo import ZoneInfo,ZoneInfoNotFoundError
from gi.repository import Adw,Gio,GLib,Gtk
from clock_service import ClockService
from clock_values import wall_candidates,microseconds


class ClockDialog(Adw.Dialog):
    def __init__(self):
        super().__init__(title='Date & time',content_width=600,content_height=660)
        self.add_css_class('native-device-settings')
        self.closed=self.updating=False;self.service=None
        self.zone_names=[];self.zone_base=None;self.confirmation=None;self.manual=None
        self.timer=0;self.interface=Gio.Settings.new('org.gnome.desktop.interface')
        self.handler=self.interface.connect('changed',lambda *_:self.render())
        self.connect('closed',lambda *_:self.cleanup())
        toolbar=Adw.ToolbarView();self.set_child(toolbar)
        header=Adw.HeaderBar();toolbar.add_top_bar(header)
        refresh=Gtk.Button(icon_name='view-refresh-symbolic',tooltip_text='Refresh date and time settings')
        refresh.connect('clicked',lambda *_:self.service.refresh(True) if self.service else None);header.pack_end(refresh)
        self.banner=Adw.Banner(revealed=False);toolbar.add_top_bar(self.banner)
        page=Adw.PreferencesPage();toolbar.set_content(page)
        status=Adw.PreferencesGroup();page.add(status)
        self.clock=Adw.ActionRow(title='Reading the system clock…',use_markup=False)
        self.clock.set_title_lines(2);self.clock.set_subtitle_lines(2)
        self.clock.add_prefix(Gtk.Image(icon_name='preferences-system-time-symbolic',pixel_size=32));status.add(self.clock)
        automatic=Adw.PreferencesGroup();page.add(automatic)
        self.ntp=Adw.SwitchRow(title='Automatic date & time',use_markup=False)
        self.ntp.connect('notify::active',self.change_ntp);automatic.add(self.ntp)
        self.manual_row=Adw.ActionRow(title='Set date & time',use_markup=False,activatable=True)
        self.manual_row.add_suffix(Gtk.Image(icon_name='go-next-symbolic'))
        self.manual_row.connect('activated',lambda *_:self.open_manual());automatic.add(self.manual_row)
        zone=Adw.PreferencesGroup(title='Time zone',description='Choose a region or city, then apply. This setting applies to the whole device.')
        page.add(zone)
        self.zone=Adw.ComboRow(title='Region / city',use_markup=False,enable_search=True)
        self.zone.set_expression(Gtk.PropertyExpression.new(Gtk.StringObject,None,'string'))
        self.zone.set_search_match_mode(Gtk.StringFilterMatchMode.SUBSTRING)
        self.zone.connect('notify::selected',lambda *_:self.zone_selection());zone.add(self.zone)
        self.apply_zone=Gtk.Button(label='Apply time zone',halign=Gtk.Align.END)
        self.apply_zone.connect('clicked',lambda *_:self.confirm_zone());zone.add(self.apply_zone)
        appearance=Adw.PreferencesGroup(title='Clock appearance',description='Your clock preferences are shared with the Shelf and lock screen.')
        page.add(appearance)
        self.format=Adw.ComboRow(title='Time format',model=Gtk.StringList.new(['12-hour','24-hour']),use_markup=False)
        self.format.connect('notify::selected',self.change_format);appearance.add(self.format)
        for key,title in (('clock-show-date','Date in the Shelf'),('clock-show-weekday','Weekday in the Shelf')):
            row=Adw.SwitchRow(title=title,use_markup=False)
            self.interface.bind(key,row,'active',Gio.SettingsBindFlags.DEFAULT);appearance.add(row)
        note=Adw.PreferencesGroup(description='System changes may ask for administrator authentication. The hardware-clock UTC/local-time policy is preserved.')
        page.add(note)
        self.service=ClockService(self.render);self.render();self.tick()

    def current_zone(self):return self.service.properties.get('Timezone','') if self.service else ''

    def tick(self):
        self.timer=0
        if self.closed:return False
        self.render_clock()
        now=GLib.get_real_time()/1000000
        self.timer=GLib.timeout_add(max(250,int((60-now%60)*1000)),self.tick)
        return False

    def render_clock(self):
        zone=self.current_zone()
        try:now=datetime.now(ZoneInfo(zone))
        except (ValueError,ZoneInfoNotFoundError):
            self.clock.set_title('System clock');self.clock.set_subtitle('Time-zone information is unavailable.');return
        pattern='%A, %d %B · %H:%M' if self.interface.get_string('clock-format')=='24h' else '%A, %d %B · %I:%M %p'
        self.clock.set_title(now.strftime(pattern));self.clock.set_subtitle(zone.replace('_',' '))

    def render(self):
        if self.closed or self.updating or not self.service:return
        self.updating=True
        try:
            model=self.service;properties=model.properties;busy=model.operation is not None
            self.set_can_close(not busy)
            self.banner.set_title(model.error or ('Waiting for the system to confirm your change…' if busy else ''))
            self.banner.set_revealed(bool(model.error or busy))
            self.ntp.set_active(bool(properties.get('NTP')))
            self.ntp.set_sensitive(model.available and bool(properties.get('CanNTP')) and not busy)
            self.ntp.set_subtitle('Use the configured network time service.' if properties.get('CanNTP')
                else 'No supported network time service is installed.' if model.available else 'System time service unavailable.')
            self.manual_row.set_sensitive(model.available and not properties.get('NTP',True) and not busy)
            self.manual_row.set_subtitle('Turn off automatic date & time to set the clock manually.' if properties.get('NTP') else 'Choose a date and time, then confirm the change.')
            actual=self.current_zone()
            visible_zones=model.zones if model.available and actual in model.zones else []
            if self.zone_names!=visible_zones or self.zone_base!=actual:
                self.zone_names=list(visible_zones);self.zone_base=actual
                self.zone.set_model(Gtk.StringList.new([n.replace('_',' ') for n in self.zone_names]))
                self.zone.set_selected(self.zone_names.index(actual) if actual in self.zone_names else Gtk.INVALID_LIST_POSITION)
            self.zone.set_subtitle('Time-zone information is unavailable.' if not model.available else '')
            self.zone.set_sensitive(model.available and bool(self.zone_names) and not busy)
            self.format.set_selected(0 if self.interface.get_string('clock-format')=='12h' else 1)
            self.format.set_sensitive(self.interface.is_writable('clock-format'))
            self.render_clock()
        finally:self.updating=False
        self.zone_selection()

    def zone_selection(self):
        if not self.service:return
        index=self.zone.get_selected()
        self.apply_zone.set_sensitive(self.service.available and self.service.operation is None
            and index<len(self.zone_names) and self.zone_names[index]!=self.current_zone())

    def confirm_zone(self):
        index=self.zone.get_selected()
        if self.confirmation or index>=len(self.zone_names):return
        zone=self.zone_names[index]
        try:preview=datetime.now(ZoneInfo(zone)).strftime('%A, %d %B · %H:%M %Z')
        except (ValueError,ZoneInfoNotFoundError):return
        dialog=Adw.AlertDialog(heading='Change time zone?',body=zone.replace('_',' ')+'\n'+preview)
        dialog.set_body_use_markup(False);dialog.add_response('cancel','Cancel');dialog.add_response('apply','Apply')
        dialog.set_default_response('cancel');dialog.set_close_response('cancel')
        dialog.set_response_appearance('apply',Adw.ResponseAppearance.SUGGESTED);self.confirmation=dialog
        def response(_dialog,result):
            self.confirmation=None
            if result=='apply' and not self.closed:self.service.set_timezone(zone)
        dialog.connect('response',response);dialog.present(self)

    def change_ntp(self,row,_):
        if not self.updating and self.service:self.service.set_ntp(row.get_active())

    def change_format(self,row,_):
        if not self.updating and row.get_selected()<2:
            self.interface.set_string('clock-format','12h' if row.get_selected()==0 else '24h')

    def open_manual(self):
        if self.manual and not self.manual.closed:return
        zone=self.current_zone()
        try:self.manual=ManualClock(zone,self.service.set_time)
        except (ValueError,ZoneInfoNotFoundError):return
        self.manual.present(self)

    def cleanup(self):
        if self.closed:return
        self.closed=True
        if self.timer:GLib.source_remove(self.timer);self.timer=0
        self.interface.disconnect(self.handler)
        if self.confirmation:self.confirmation.close();self.confirmation=None
        if self.manual:self.manual.force_close()
        if self.service:self.service.close()


class ManualClock(Adw.Dialog):
    def __init__(self,zone,apply):
        super().__init__(title='Set date & time',content_width=440,content_height=620)
        self.zone=zone;self.apply=apply;self.closed=False;self.selected=None;self.confirmation=None
        self.connect('closed',lambda *_:self.cleanup())
        now=datetime.now(ZoneInfo(zone))
        toolbar=Adw.ToolbarView();self.set_child(toolbar);toolbar.add_top_bar(Adw.HeaderBar())
        page=Adw.PreferencesPage();toolbar.set_content(page)
        date=Adw.PreferencesGroup(title='Date');page.add(date)
        self.calendar=Gtk.Calendar(halign=Gtk.Align.CENTER);date.add(self.calendar)
        self.calendar.select_day(GLib.DateTime.new_local(now.year,now.month,now.day,12,0,0))
        time_group=Adw.PreferencesGroup(title='Time',description=zone.replace('_',' '));page.add(time_group)
        fields=Gtk.Box(spacing=12,halign=Gtk.Align.CENTER);time_group.add(fields)
        self.values=[]
        for title,limit,current in (('Hour (24-hour)',23,now.hour),('Minute',59,now.minute),('Second',59,now.second)):
            field=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6)
            field.append(Gtk.Label(label=title,css_classes=['caption']))
            row=Gtk.SpinButton.new_with_range(0,limit,1);row.set_value(current);row.set_numeric(True)
            row.update_property([Gtk.AccessibleProperty.LABEL],[title])
            row.connect('value-changed',lambda *_:self.validate());field.append(row);fields.append(field);self.values.append(row)
        self.ambiguity=Adw.PreferencesGroup(title='This time occurs twice',description='Clocks move back on this date. Choose which occurrence you mean.')
        page.add(self.ambiguity);self.choices=[]
        for index in range(2):
            button=Gtk.CheckButton()
            if self.choices:button.set_group(self.choices[0])
            button.connect('toggled',lambda choice,i=index:self.choose(i) if choice.get_active() else None)
            self.ambiguity.add(button);self.choices.append(button)
        self.error=Gtk.Label(wrap=True,xalign=0,css_classes=['error']);errors=Adw.PreferencesGroup();errors.add(self.error);page.add(errors)
        self.save=Gtk.Button(label='Review change',css_classes=['suggested-action'],halign=Gtk.Align.FILL)
        self.save.connect('clicked',lambda *_:self.review());errors.add(self.save)
        self.calendar.connect('day-selected',lambda *_:self.validate())
        for name in ('year','month','day'):self.calendar.connect('notify::'+name,lambda *_:self.validate())
        self.validate()

    def validate(self):
        if self.closed or not hasattr(self,'save'):return
        self.selected=None;self.candidates=[];self.save.set_sensitive(False)
        for button in self.choices:button.set_active(False)
        day=self.calendar.get_date()
        try:self.candidates=wall_candidates(self.zone,day.get_year(),day.get_month(),day.get_day_of_month(),*[round(row.get_value()) for row in self.values])
        except (ValueError,ZoneInfoNotFoundError) as error:self.error.set_label(str(error))
        else:
            self.error.set_label('This time does not exist because clocks move forward. Choose another time.' if not self.candidates else '')
        self.ambiguity.set_visible(len(self.candidates)==2)
        if self.candidates and any(not 0<=microseconds(value)<=4102444799000000 for value in self.candidates):
            self.candidates=[];self.ambiguity.set_visible(False)
            self.error.set_label('Choose a time between 1970 and 2099 in UTC.')
        if len(self.candidates)==1:self.selected=self.candidates[0];self.save.set_sensitive(True)
        elif len(self.candidates)==2:
            for index,(button,value) in enumerate(zip(self.choices,self.candidates)):
                button.set_label(('Earlier' if index==0 else 'Later')+' · '+value.strftime('%H:%M:%S %Z (UTC%z)'))

    def choose(self,index):
        if len(self.candidates)==2:self.selected=self.candidates[index];self.save.set_sensitive(True)

    def review(self):
        if not self.selected or self.confirmation:return
        value=self.selected
        dialog=Adw.AlertDialog(heading='Set the device clock?',body=value.strftime('%A, %d %B %Y\n%H:%M:%S %Z (UTC%z)')+'\n\nAn incorrect clock can interrupt secure connections and updates.')
        dialog.set_body_use_markup(False);dialog.add_response('cancel','Cancel');dialog.add_response('apply','Set time')
        dialog.set_default_response('cancel');dialog.set_close_response('cancel')
        dialog.set_response_appearance('apply',Adw.ResponseAppearance.SUGGESTED);self.confirmation=dialog
        def response(_dialog,result):
            self.confirmation=None
            if result=='apply' and not self.closed:self.apply(microseconds(value));self.close()
        dialog.connect('response',response);dialog.present(self)

    def cleanup(self):
        if self.closed:return
        self.closed=True
        if self.confirmation:self.confirmation.close();self.confirmation=None
