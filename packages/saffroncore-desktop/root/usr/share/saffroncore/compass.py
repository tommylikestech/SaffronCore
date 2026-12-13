#!/usr/bin/python3
"""Small local launcher with explicit browser web search."""
from pathlib import Path
import subprocess
import sys
import threading
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango
from interface import apply as apply_interface
from search_core import rank, find_files, web_url, safe_web_url

SETTINGS = [
 ('Customize SaffronCore', 'Appearance, widgets, taskbar and productivity', ['saffroncore-welcome'], 'personalize home'),
 ('Appearance', 'Wallpaper, accent color and effects', ['saffroncore-welcome','--page=appearance'], 'theme glass color background'),
 ('Taskbar', 'Pinned apps and taskbar appearance', ['saffroncore-welcome','--page=taskbar'], 'dock icons size reorder'),
 ('Desktop widgets', 'Clock, calendar and Focus widgets', ['saffroncore-welcome','--page=widgets'], 'cards position'),
 ('Productivity Bar', 'Media, position and visibility', ['saffroncore-welcome','--page=productivity'], 'autohide focus'),
 ('Search settings', 'Choose what Ask SaffronCore searches', ['saffroncore-welcome','--page=search'], 'files web privacy'),
 ('SaffronCore updates', 'New desktop releases in Home', ['saffroncore-welcome','--page=updates'], 'ota usb upgrade version'),
 ('Apps & system updates', 'Debian apps, drivers and security fixes in Home', ['saffroncore-welcome','--page=packages'], 'apt packages libraries security'),
 *[(name, 'Device settings in SaffronCore Home', ['saffroncore-welcome', '--device-panel', panel], keywords) for name,panel,keywords in [
   ('Wi-Fi','wifi','wireless internet network'),('Bluetooth','bluetooth','devices pairing'),('Sound','sound','audio microphone volume'),
   ('Displays','display','monitor resolution scaling'),('Keyboard','keyboard','shortcuts input'),('Power','power','battery sleep'),
   ('Date & time','system/datetime','clock timezone'),('Users','system/users','account password')]],
]


class Ask(Adw.Application):
    def __init__(self):
        super().__init__(application_id='org.saffroncore.Compass', flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.connect('command-line', self.command_line)
        self.window = None
        self.generation = 0
        self.timer = 0
        self.mode = 'All'
        self.source = Gio.Settings.new('org.gnome.shell.extensions.saffroncore')

    def command_line(self, _, command):
        query = ' '.join(command.get_arguments()[1:])
        if not self.window:
            self.build()
        self.entry.set_text(query)
        self.window.present()
        self.entry.grab_focus()
        return 0

    def build(self):
        if not getattr(self, '_css', None):
            self._css = Gtk.CssProvider()
            self._css.load_from_path(str(Path(__file__).with_name('ask.css')))
            Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), self._css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.mode = 'All'
        self.rendered_query = ''
        self.window = Adw.ApplicationWindow(application=self, title='Ask SaffronCore', default_width=660, default_height=1, resizable=False)
        apply_interface(self.window)
        self.window.add_css_class('ask-window')
        self.window.connect('close-request', self.close)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        root.add_css_class('ask-root')
        self.window.set_content(root)
        bar = Gtk.Box(spacing=12)
        bar.add_css_class('ask-search-bar')
        brand = Gtk.Image.new_from_icon_name('saffroncore');brand.set_pixel_size(30)
        brand.set_tooltip_text('Ask SaffronCore');bar.append(brand)
        self.entry = Gtk.SearchEntry(placeholder_text='What are you looking for?', hexpand=True)
        self.entry.add_css_class('ask-entry')
        self.entry.set_search_delay(140)
        self.entry.connect('search-changed', lambda *_: self.local_search())
        self.entry.connect('activate', lambda *_: self.activate_selected())
        bar.append(self.entry)
        close = Gtk.Button(icon_name='window-close-symbolic', tooltip_text='Close · Esc')
        close.add_css_class('flat');close.connect('clicked', lambda *_: self.window.close());bar.append(close)
        handle=Gtk.WindowHandle();handle.set_child(bar);root.append(handle)
        filters = Gtk.Box(spacing=3)
        filters.add_css_class('ask-filters')
        first = None
        for name in ('All','Apps','Files','Settings','Web'):
            button = Gtk.ToggleButton(label=name)
            button.add_css_class('flat');button.add_css_class('ask-filter')
            if first:button.set_group(first)
            else:first=button;button.set_active(True)
            button.connect('toggled', self.filter_changed, name)
            filters.append(button)
        root.append(filters)
        self.list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        self.list.add_css_class('ask-results')
        self.list.connect('row-activated', lambda _, row: self.open_result(row.item))
        self.scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, max_content_height=360, propagate_natural_height=True)
        self.scroll.set_child(self.list)
        self.window.connect('map', lambda *_: self.fit_results())
        self.results = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN, transition_duration=180)
        self.results.set_child(self.scroll);root.append(self.results)
        footer = Gtk.Box(spacing=12);footer.add_css_class('ask-footer')
        self.message = Gtk.Label(label='Apps, files and settings', wrap=True, xalign=0, hexpand=True, max_width_chars=48)
        self.message.add_css_class('dim-label')
        self.message.set_tooltip_text('Typing searches this device. Web search opens Bing in your browser only when submitted. Hidden folders and symlinks are excluded from file search.')
        footer.append(self.message)
        keys_hint = Gtk.Label(label='↑↓  Select     ↵  Open     Esc  Close')
        keys_hint.add_css_class('ask-keys');footer.append(keys_hint);root.append(footer)
        keys = Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keys.connect('key-pressed', self.key)
        self.window.add_controller(keys)
        self.apps = [{'title': info.get_display_name(), 'detail': info.get_description() or 'Application',
                      'keywords': ' '.join(info.get_keywords() or []) if isinstance(info,Gio.DesktopAppInfo) else '',
                      'kind': 'App', 'app': info, 'icon': info.get_icon()} for info in Gio.AppInfo.get_all() if info.should_show()]
        self.actions = [{'title': title,'detail': detail,'argv': argv,'keywords': words,'kind':'Setting','icon':'preferences-system-symbolic'}
                        for title,detail,argv,words in SETTINGS]

    def fit_results(self):
        monitor = Gdk.Display.get_default().get_monitor_at_surface(self.window.get_surface())
        if monitor:
            self.scroll.set_min_content_height(0)
            self.scroll.set_max_content_height(max(100, min(360, monitor.get_geometry().height - 230)))
            self.size_results()

    def size_results(self):
        height=self.list.measure(Gtk.Orientation.VERTICAL,max(1,self.scroll.get_width() or 620))[1]
        self.scroll.set_min_content_height(min(self.scroll.get_max_content_height(),height))

    def filter_changed(self, button, name):
        if button.get_active():self.mode=name;self.local_search()

    def close(self, *_):
        self.generation += 1
        self.window = None
        return False

    def key(self, _, key, code, modifiers):
        if key == Gdk.KEY_Escape:self.window.close();return True
        if key in (Gdk.KEY_Down,Gdk.KEY_Up):
            rows=[];row=self.list.get_first_child()
            while row:rows.append(row);row=row.get_next_sibling()
            if rows:
                selected=self.list.get_selected_row();index=rows.index(selected) if selected in rows else -1
                selected=rows[(index+(1 if key==Gdk.KEY_Down else -1))%len(rows)]
                self.list.select_row(selected)
                self.ensure_visible(selected)
            return True
        if key in (Gdk.KEY_Return,Gdk.KEY_KP_Enter) and modifiers & Gdk.ModifierType.ALT_MASK:
            self.web_search();return True
        return False

    def ensure_visible(self, row):
        bounds=row.get_allocation();adjustment=self.scroll.get_vadjustment()
        top=adjustment.get_value();bottom=top+adjustment.get_page_size()
        if bounds.y < top:adjustment.set_value(bounds.y)
        elif bounds.y+bounds.height > bottom:adjustment.set_value(bounds.y+bounds.height-adjustment.get_page_size())

    def local_search(self):
        if not self.window:return
        self.generation += 1
        generation=self.generation;query=self.entry.get_text().strip()[:500]
        if not query:
            self.render([]);self.message.set_text('Apps, files and settings');return
        if self.mode=='Web':
            self.render([self.web_action(query)] if self.source.get_boolean('search-web') else [])
            self.message.set_text('Press Enter to search Bing in your browser, or choose a local category.' if self.source.get_boolean('search-web') else 'Web search is off. Change it in SaffronCore Home → Search.');return
        if self.mode=='Files' and not self.source.get_boolean('search-files'):
            self.render([]);self.message.set_text('File search is off. Change it in SaffronCore Home → Search.');return
        pool=[]
        if self.mode in ('All','Apps'):pool+=self.apps
        if self.mode in ('All','Settings'):pool+=self.actions
        matches=rank(pool,query,6)
        self.render(matches+([self.web_action(query)] if self.mode=='All' and self.source.get_boolean('search-web') else []))
        self.message.set_text('On this device · Alt+Enter for web' if self.source.get_boolean('search-web') else 'On this device')
        if self.mode in ('All','Files') and self.source.get_boolean('search-files') and len(query)>=2:
            def work():
                files,partial=find_files(Path.home(),query,lambda:generation!=self.generation)
                GLib.idle_add(self.files_ready,generation,matches,files,partial,query)
            threading.Thread(target=work,daemon=True).start()

    def web_action(self, query):
        return {'title':'Search the web','detail':query+' · Opens Bing in your browser','kind':'Search','query':query,'icon':'system-search-symbolic'}

    def files_ready(self,generation,matches,files,partial,query):
        if generation!=self.generation or not self.window:return False
        results=rank(matches+files,query,8)
        if self.mode=='All' and self.source.get_boolean('search-web'):results.append(self.web_action(query))
        self.render(results)
        self.message.set_text('Some folders were not searched' if partial else 'Matches from your home folders')
        return False

    def render(self, items):
        query = self.entry.get_text().strip()[:500]
        previous = self.list.get_selected_row()
        selected = self.result_id(previous.item) if previous and query == self.rendered_query else None
        self.rendered_query = query
        child=self.list.get_first_child()
        while child:
            next_child=child.get_next_sibling();self.list.remove(child);child=next_child
        for item in items:
            row=Gtk.ListBoxRow();row.item=item;row.add_css_class('ask-result')
            line=Gtk.Box(spacing=12)
            for side in ('top','bottom','start','end'):getattr(line,'set_margin_'+side)(10)
            icon=item.get('icon')
            image=Gtk.Image.new_from_gicon(icon) if isinstance(icon,Gio.Icon) else Gtk.Image.new_from_icon_name(icon or 'system-search-symbolic')
            image.set_pixel_size(32);line.append(image)
            words=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=4,hexpand=True)
            title=Gtk.Label(label=item['title'],xalign=0,ellipsize=Pango.EllipsizeMode.END);title.add_css_class('ask-result-title');words.append(title)
            detail=Gtk.Label(label=item.get('detail',''),xalign=0,max_width_chars=45,ellipsize=Pango.EllipsizeMode.END)
            detail.add_css_class('dim-label');detail.add_css_class('caption');words.append(detail)
            line.append(words)
            kind=Gtk.Label(label=item.get('domain',item['kind']),ellipsize=Pango.EllipsizeMode.END,max_width_chars=15)
            kind.add_css_class('ask-kind');line.append(kind);row.set_child(line);self.list.append(row)
        self.results.set_reveal_child(bool(items))
        self.size_results()
        chosen = self.list.get_row_at_index(0)
        for index, item in enumerate(items):
            if self.result_id(item) == selected:chosen = self.list.get_row_at_index(index);break
        self.list.select_row(chosen)
        if query and not items:self.message.set_text('No matches on this device')

    @staticmethod
    def result_id(item):
        return (item['kind'], item.get('path') or item.get('query') or item['title'])

    def activate_selected(self):
        # Enter during the search debounce must never launch an older result.
        if self.entry.get_text().strip()[:500] != self.rendered_query:self.local_search()
        row=self.list.get_selected_row()
        if row:self.open_result(row.item)
        elif self.entry.get_text().strip():self.web_search()

    def open_result(self,item):
        try:
            if item['kind']=='Search':self.web_search();return
            if 'app' in item:item['app'].launch([],None)
            elif 'argv' in item:subprocess.Popen(item['argv'],start_new_session=True)
            else:
                uri=Path(item['path']).as_uri() if 'path' in item else item['url']
                if 'url' in item and not safe_web_url(uri):raise ValueError('Unsupported link')
                Gio.AppInfo.launch_default_for_uri(uri,None)
            self.window.close()
        except Exception as error:self.message.set_text('Could not open this result: '+str(error))

    def web_search(self):
        query=self.entry.get_text().strip()[:500]
        if not query or not self.source.get_boolean('search-web'):
            self.message.set_text('Web search is off. Change it in SaffronCore Home → Search.');return
        try:
            Gio.AppInfo.launch_default_for_uri(web_url(query), None)
            self.window.close()
        except Exception as error:
            self.message.set_text('Could not open your browser: ' + str(error))


if __name__=='__main__':Ask().run(sys.argv)
