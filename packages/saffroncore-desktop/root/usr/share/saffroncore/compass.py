#!/usr/bin/python3
"""Small local launcher with explicit inline web search."""
from pathlib import Path
import subprocess
import sys
import threading
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango
from search_core import rank, find_files, search_web, web_url, safe_web_url

SETTINGS = [
 ('Customize SaffronCore', 'Appearance, widgets, taskbar and productivity', ['saffroncore-welcome'], 'personalize home'),
 ('Appearance', 'Wallpaper, accent color and effects', ['saffroncore-welcome','--page=appearance'], 'theme glass color background'),
 ('Taskbar', 'Pinned apps and taskbar appearance', ['saffroncore-welcome','--page=taskbar'], 'dock icons size reorder'),
 ('Desktop widgets', 'Clock, calendar and Focus widgets', ['saffroncore-welcome','--page=widgets'], 'cards position'),
 ('Productivity Bar', 'Media, position and visibility', ['saffroncore-welcome','--page=productivity'], 'autohide focus'),
 ('Search settings', 'Choose what Ask SaffronCore searches', ['saffroncore-welcome','--page=search'], 'files web privacy'),
 ('System Update', 'System releases and Debian package updates', ['saffroncore-system-update'], 'ota usb upgrade'),
 *[(name, 'System settings', ['gnome-control-center', panel], keywords) for name,panel,keywords in [
   ('Wi-Fi','wifi','wireless internet network'),('Bluetooth','bluetooth','devices pairing'),('Sound','sound','audio microphone volume'),
   ('Displays','display','monitor resolution scaling'),('Keyboard','keyboard','shortcuts input'),('Power','power','battery sleep'),
   ('Date & time','datetime','clock timezone'),('Users','user-accounts','account password')]],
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
        self.window = Adw.ApplicationWindow(application=self, title='Ask SaffronCore', default_width=640, default_height=155)
        self.window.connect('close-request', self.close)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        for side in ('top','bottom','start','end'):getattr(root,'set_margin_'+side)(16)
        self.window.set_content(root)
        bar = Gtk.Box(spacing=10)
        self.entry = Gtk.SearchEntry(placeholder_text='Apps, files, settings or the web', hexpand=True)
        self.entry.set_search_delay(180)
        self.entry.connect('search-changed', lambda *_: self.local_search())
        self.entry.connect('activate', lambda *_: self.activate_selected())
        bar.append(self.entry)
        close = Gtk.Button(icon_name='window-close-symbolic', tooltip_text='Close · Esc')
        close.add_css_class('flat');close.connect('clicked', lambda *_: self.window.close());bar.append(close)
        handle=Gtk.WindowHandle();handle.set_child(bar);root.append(handle)
        filters = Gtk.Box(spacing=6)
        first = None
        for name in ('All','Apps','Files','Settings','Web'):
            button = Gtk.ToggleButton(label=name)
            if first:button.set_group(first)
            else:first=button;button.set_active(True)
            button.connect('toggled', self.filter_changed, name)
            filters.append(button)
        root.append(filters)
        self.message = Gtk.Label(label='Search this device. Web searches are sent to Bing only when submitted.', wrap=True, xalign=0)
        self.message.add_css_class('dim-label');root.append(self.message)
        self.list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        self.list.add_css_class('boxed-list')
        self.list.connect('row-activated', lambda _, row: self.open_result(row.item))
        self.scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, max_content_height=470, propagate_natural_height=True)
        self.scroll.set_child(self.list);root.append(self.scroll)
        self.scroll.set_visible(False)
        keys = Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keys.connect('key-pressed', self.key)
        self.window.add_controller(keys)
        self.apps = [{'title': info.get_display_name(), 'detail': info.get_description() or 'Application',
                      'keywords': ' '.join(info.get_keywords() or []) if isinstance(info,Gio.DesktopAppInfo) else '',
                      'kind': 'App', 'app': info, 'icon': info.get_icon()} for info in Gio.AppInfo.get_all() if info.should_show()]
        self.actions = [{'title': title,'detail': detail,'argv': argv,'keywords': words,'kind':'Setting','icon':'preferences-system-symbolic'}
                        for title,detail,argv,words in SETTINGS]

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
                self.list.select_row(rows[(index+(1 if key==Gdk.KEY_Down else -1))%len(rows)])
            return True
        if key in (Gdk.KEY_Return,Gdk.KEY_KP_Enter) and modifiers & Gdk.ModifierType.ALT_MASK:
            self.web_search();return True
        return False

    def local_search(self):
        if not self.window:return
        self.generation += 1
        generation=self.generation;query=self.entry.get_text().strip()[:500]
        if not query:
            self.render([]);self.message.set_text('Search this device. Web searches are sent to Bing only when submitted.');return
        if self.mode=='Web':
            self.render([self.web_action(query)] if self.source.get_boolean('search-web') else [])
            self.message.set_text('Press Enter to search Bing, or choose a local search category.' if self.source.get_boolean('search-web') else 'Web search is off. Change it in SaffronCore Home → Search.');return
        if self.mode=='Files' and not self.source.get_boolean('search-files'):
            self.render([]);self.message.set_text('File search is off. Change it in SaffronCore Home → Search.');return
        pool=[]
        if self.mode in ('All','Apps'):pool+=self.apps
        if self.mode in ('All','Settings'):pool+=self.actions
        matches=rank(pool,query,6)
        self.render(matches+([self.web_action(query)] if self.mode=='All' and self.source.get_boolean('search-web') else []))
        self.message.set_text('Local results · Enter to open · Alt+Enter to search the web')
        if self.mode in ('All','Files') and self.source.get_boolean('search-files') and len(query)>=2:
            def work():
                files,partial=find_files(Path.home(),query,lambda:generation!=self.generation)
                GLib.idle_add(self.files_ready,generation,matches,files,partial,query)
            threading.Thread(target=work,daemon=True).start()

    def web_action(self, query):
        return {'title':'Search the web','detail':query+' · Bing results here','kind':'Search','query':query,'icon':'system-search-symbolic'}

    def files_ready(self,generation,matches,files,partial,query):
        if generation!=self.generation or not self.window:return False
        results=rank(matches+files,query,8)
        if self.mode=='All' and self.source.get_boolean('search-web'):results.append(self.web_action(query))
        self.render(results)
        self.message.set_text(('Some folders were not searched. ' if partial else '')+'Files: names in your home folders; hidden folders and symlinks are excluded.')
        return False

    def render(self, items):
        child=self.list.get_first_child()
        while child:
            next_child=child.get_next_sibling();self.list.remove(child);child=next_child
        for item in items:
            row=Gtk.ListBoxRow();row.item=item
            line=Gtk.Box(spacing=12)
            for side in ('top','bottom','start','end'):getattr(line,'set_margin_'+side)(12)
            icon=item.get('icon')
            image=Gtk.Image.new_from_gicon(icon) if isinstance(icon,Gio.Icon) else Gtk.Image.new_from_icon_name(icon or 'system-search-symbolic')
            image.set_pixel_size(24);line.append(image)
            words=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=4,hexpand=True)
            title=Gtk.Label(label=item['title'],xalign=0,ellipsize=Pango.EllipsizeMode.END);title.add_css_class('heading');words.append(title)
            detail=Gtk.Label(label=item.get('detail',''),xalign=0,wrap=True,lines=3,max_width_chars=65,ellipsize=Pango.EllipsizeMode.END)
            detail.add_css_class('dim-label');words.append(detail)
            line.append(words)
            kind=Gtk.Label(label=item.get('domain',item['kind']),ellipsize=Pango.EllipsizeMode.END,max_width_chars=15)
            kind.add_css_class('caption');line.append(kind);row.set_child(line);self.list.append(row)
        self.scroll.set_visible(bool(items))
        self.list.select_row(self.list.get_row_at_index(0))
        self.window.set_default_size(640,155 if not items else min(680,180+len(items)*70))

    def activate_selected(self):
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
        self.generation+=1;generation=self.generation
        self.render([]);self.message.set_text('Searching Bing… Results will appear here.')
        def work():
            try:results=search_web(query);error=None
            except Exception as exception:results=[];error=str(exception)
            GLib.idle_add(self.web_ready,generation,query,results,error)
        threading.Thread(target=work,daemon=True).start()

    def web_ready(self,generation,query,results,error):
        if generation!=self.generation or not self.window:return False
        fallback={'title':'Open this search in your browser','detail':query,'url':web_url(query),'kind':'Web','icon':'web-browser-symbolic'}
        self.render(results+[fallback])
        self.message.set_text('Web search unavailable: '+error if error else ('Bing · Select a result to open it in your browser.' if results else 'No web results returned.'))
        return False


if __name__=='__main__':Ask().run(sys.argv)
