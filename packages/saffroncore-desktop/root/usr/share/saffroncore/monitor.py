#!/usr/bin/python3
"""SaffronCore System Monitor. Unprivileged, sampled only while visible."""
import os
from pathlib import Path
import shutil
import signal
import threading
import time

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, GLib, Gtk, Pango

HZ = os.sysconf('SC_CLK_TCK')
PAGE = os.sysconf('SC_PAGE_SIZE')
APPS = {
    b'/usr/share/saffroncore/native/shell.py': 'SaffronCore Desktop',
    b'/usr/share/saffroncore/welcome.py': 'SaffronCore Home',
    b'/usr/share/saffroncore/clock.py': 'SaffronCore Clock',
    b'/usr/share/saffroncore/monitor.py': 'System Monitor',
    b'/usr/share/saffroncore/android_apps.py': 'Android Apps',
    b'/usr/share/saffroncore/download_watch.py': 'File Check',
}


def process(folder):
    # A process name can contain spaces and parentheses. PID plus kernel
    # start time identifies one instance across samples.
    raw = (folder/'stat').read_bytes()
    prefix, fields = raw.rsplit(b') ', 1)
    fields = fields.split()
    name = prefix.partition(b'(')[2].decode(errors='replace')
    if name.startswith('python') and folder.stat().st_uid == os.getuid():
        try:
            with (folder/'cmdline').open('rb') as stream:
                args = stream.read(192).split(b'\0')[1:3]
            name = next((APPS[arg] for arg in args if arg in APPS), name)
        except OSError:
            pass
    key = int(folder.name), int(fields[19])
    return key, (' '.join(name.split()), (int(fields[11])+int(fields[12])) / HZ,
                 max(0, int(fields[21])) * PAGE, folder.stat().st_uid)


def sample():
    with open('/proc/stat') as source:
        cpu = list(map(int, source.readline().split()[1:9]))
    memory = {line.split(':')[0]: int(line.split()[1])*1024
              for line in Path('/proc/meminfo').read_text().splitlines()}
    disk = shutil.disk_usage(Path.home())
    rows = {}
    for path in Path('/proc').iterdir():
        if path.name.isdigit():
            try:
                key, row = process(path)
                rows[key] = row
            except (OSError, IndexError, ValueError):
                continue
    return (time.monotonic(), sum(cpu), cpu[3]+cpu[4], memory, disk, rows)


def end_process(key):
    # Bind the request to a pidfd before rechecking the original instance.
    pid, _start = key
    if pid in (1, os.getpid()):
        raise PermissionError()
    fd = os.pidfd_open(pid)
    try:
        current, row = process(Path('/proc')/str(pid))
        if key != current or row[3] != os.getuid():
            raise PermissionError()
        signal.pidfd_send_signal(fd, signal.SIGTERM)
    finally:
        os.close(fd)


class Monitor(Adw.Application):
    def __init__(self):
        super().__init__(application_id='org.saffroncore.Monitor')
        self.previous = None
        self.rows = []
        self.timer = 0
        self.busy = False
        self.window = None

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.window = Adw.ApplicationWindow(application=self, title='SaffronCore System Monitor',
                                            default_width=820, default_height=610)
        view = Adw.ToolbarView()
        header = Adw.HeaderBar()
        header.set_title_widget(Adw.WindowTitle(title='System Monitor', subtitle='SaffronCore'))
        view.add_top_bar(header)
        self.window.set_content(view)
        toast = self.toast = Adw.ToastOverlay()
        view.set_content(toast)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14,
                      margin_top=12, margin_bottom=16, margin_start=18, margin_end=18)
        toast.set_child(box)
        summary = Gtk.Box(spacing=10, homogeneous=True)
        box.append(summary)
        self.metrics = []
        for title in ('Processor', 'Memory', 'Home disk'):
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=['card'])
            card.append(Gtk.Label(label=title, xalign=0, margin_start=14, margin_top=12,
                                  css_classes=['dim-label', 'caption']))
            text = Gtk.Label(label='…', xalign=0, margin_start=14, margin_end=12,
                             margin_top=6, margin_bottom=10, css_classes=['title-3'])
            bar = Gtk.ProgressBar(margin_start=14, margin_end=14, margin_bottom=12)
            card.append(text)
            card.append(bar)
            summary.append(card)
            self.metrics.append((text, bar))
        controls = Gtk.Box(spacing=10)
        box.append(controls)
        self.listing_rows = None
        self.search = Gtk.SearchEntry(placeholder_text='Find a process or PID', hexpand=True)
        self.search.connect('search-changed', self.render)
        controls.append(self.search)
        self.order = Gtk.DropDown.new_from_strings(['Memory', 'CPU', 'Name'])
        self.order.connect('notify::selected', self.render)
        controls.append(self.order)
        self.listing = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=['boxed-list'])
        box.append(Gtk.ScrolledWindow(child=self.listing, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER))
        self.caption = Gtk.Label(xalign=0, wrap=True, css_classes=['caption', 'dim-label'])
        box.append(self.caption)
        self.window.connect('map', self.start)
        self.window.connect('unmap', self.stop)
        self.window.present()

    def start(self, *_):
        self.update()
        self.timer = GLib.timeout_add_seconds(3, self.update)

    def stop(self, *_):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0

    def update(self):
        if not self.busy:
            self.busy = True
            def worker():
                try:
                    result = sample()
                except (OSError, ValueError, IndexError):
                    result = None
                GLib.idle_add(self.loaded, result)
            threading.Thread(target=worker, daemon=True).start()
        return True

    def loaded(self, result):
        self.busy = False
        if not self.window.get_mapped():
            return False
        if not result:
            self.caption.set_label('Cannot read system information. Retrying…')
            return False
        now, total, idle, memory, disk, processes = result
        then, old, rest, _, _, rows = self.previous or result
        self.previous = result
        cpu = max(0, min(1, 1-(idle-rest)/(total-old))) if total > old else 0
        ram = memory['MemTotal']
        used = ram-memory['MemAvailable']
        for (text, bar), (label, percent) in zip(self.metrics, (
            (f'{cpu:.0%}' if total > old else 'Measuring…', cpu),
            (f'{used/2**30:.1f} / {ram/2**30:.1f} GiB', used/ram),
            (f'{disk.free/2**30:.1f} GiB free', disk.used/max(1,disk.total)))):
            text.set_label(label)
            bar.set_fraction(percent)
        self.rows = [(name, key, resident,
                      max(0, ticks-rows.get(key, (None,ticks))[1]) * 100/max(.01,now-then), owner)
                     for key, (name,ticks,resident,owner) in processes.items()]
        self.render()
        return False

    def render(self, *_):
        query = self.search.get_text().casefold().strip()
        rows = [r for r in self.rows if query in r[0].casefold() or query in str(r[1][0])]
        rows.sort(key=(lambda r:-r[2], lambda r:-r[3], lambda r:r[0].casefold())[self.order.get_selected()])
        visible = (len(rows), rows[:60])
        if visible == self.listing_rows:
            return
        self.listing_rows = visible
        self.caption.set_label(f'Showing {min(len(rows),60)} of {len(rows)} processes  ·  '
                               'CPU per core  ·  Resident memory  ·  Updates every 3 seconds')
        # Reuse rows. A confirmation always captures the identity shown at click.
        for i, (name, key, resident, cpu, owner) in enumerate(rows[:60]):
            row = self.listing.get_row_at_index(i)
            if row is None:
                row = Gtk.ListBoxRow(activatable=False)
                line = Gtk.Box(spacing=10, margin_start=14, margin_end=10, margin_top=5, margin_bottom=5)
                row.set_child(line)
                row.fields = [Gtk.Label(xalign=0 if n == 0 else 1, hexpand=n==0, width_chars=w,
                              ellipsize=Pango.EllipsizeMode.END) for n,w in enumerate((9,6,8,10))]
                for item in row.fields:
                    line.append(item)
                row.end = Gtk.Button(icon_name='process-stop-symbolic', css_classes=['flat'],
                                     tooltip_text='End this process…')
                row.end.connect('clicked', lambda _button, r=row: self.confirm(r.target))
                line.append(row.end)
                self.listing.append(row)
            row.target = (key, name)
            for cell, value in zip(row.fields, (name, str(key[0]), f'{cpu:.1f}%', f'{resident/2**20:.1f} MiB')):
                if cell.get_label() != value:
                    cell.set_label(value)
            row.end.set_sensitive(owner==os.getuid() and key[0] not in (1,os.getpid()))
        while row := self.listing.get_row_at_index(min(60,len(rows))):
            self.listing.remove(row)

    def confirm(self, target):
        key, name = target
        dialog = Adw.AlertDialog(heading='End this process?', body_use_markup=False,
                                 body=f'{name} (PID {key[0]}) may lose unsaved work or interrupt your session.')
        dialog.add_response('cancel','Cancel')
        dialog.add_response('end','End process')
        dialog.set_close_response('cancel')
        dialog.set_default_response('cancel')
        dialog.set_response_appearance('end', Adw.ResponseAppearance.DESTRUCTIVE)
        def respond(_dialog, answer):
            if answer == 'end':
                try:
                    end_process(key)
                except (OSError, ValueError, IndexError):
                    self.toast.add_toast(Adw.Toast(title='Process ended or permission denied.'))
                self.update()
        dialog.connect('response', respond)
        dialog.present(self.window)


if __name__ == '__main__':
    raise SystemExit(Monitor().run())
