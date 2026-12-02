#!/usr/bin/python3
"""Small local notes and checklist app; no daemon, network, or shell execution."""
import json
import os
from pathlib import Path
import tempfile
import uuid
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gio, GLib, Gtk
from interface import apply as apply_interface


class Notes(Adw.Application):
    def __init__(self):
        from migration import move_data
        move_data()
        super().__init__(application_id='org.saffroncore.Notes')
        self.path = Path(GLib.get_user_data_dir()) / 'saffroncore' / 'notes.json'
        self.data = {'notes': [], 'tasks': []}
        self.load_error = None
        self.pending = 0
        self.current = None
        self.loading = False
        self.window = None
        try:
            if self.path.exists():
                if self.path.stat().st_size > 8 * 1024 * 1024:
                    raise ValueError('The notes file is too large to open safely.')
                data = json.loads(self.path.read_text())
                if not isinstance(data, dict) or not isinstance(data.get('notes'), list) or not isinstance(data.get('tasks'), list):
                    raise ValueError('The notes file has an invalid structure.')
                for note in data['notes']:
                    if not isinstance(note.get('id'), str) or not isinstance(note.get('text'), str):
                        raise ValueError('A note has an invalid structure.')
                for task in data['tasks']:
                    if not isinstance(task.get('text'), str) or not isinstance(task.get('done'), bool):
                        raise ValueError('A task has an invalid structure.')
                self.data = data
        except (OSError, ValueError, TypeError, AttributeError) as error:
            self.load_error = str(error)
        self.connect('activate', self.activate)
        for name, handler, keys in [('new', self.new_note, ['<Primary>n']), ('save', self.save, ['<Primary>s'])]:
            action = Gio.SimpleAction.new(name, None)
            action.connect('activate', lambda _a, _p, callback=handler: callback())
            self.add_action(action)
            self.set_accels_for_action('app.' + name, keys)

    def activate(self, *_):
        if self.window:
            self.window.present()
            return
        self.window = Adw.ApplicationWindow(application=self, title='SaffronCore Notes', default_width=870, default_height=610)
        apply_interface(self.window)
        self.window.connect('close-request', self.close)
        self.toast = Adw.ToastOverlay()
        self.window.set_content(self.toast)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.toast.set_child(outer)
        header = Adw.HeaderBar()
        outer.append(header)
        self.stack = Adw.ViewStack()
        self.stack.set_vexpand(True)
        switcher = Adw.ViewSwitcher(stack=self.stack, policy=Adw.ViewSwitcherPolicy.WIDE)
        header.set_title_widget(switcher)
        new = Gtk.Button(icon_name='list-add-symbolic', tooltip_text='New note · Ctrl N', action_name='app.new')
        header.pack_start(new)
        export = Gtk.Button(icon_name='document-save-as-symbolic', tooltip_text='Export the selected note')
        export.connect('clicked', lambda *_: self.export_note())
        header.pack_end(export)
        delete = Gtk.Button(icon_name='user-trash-symbolic', tooltip_text='Delete the selected note')
        delete.connect('clicked', lambda *_: self.delete_note())
        header.pack_end(delete)
        outer.append(self.stack)
        notes = Gtk.Box(spacing=0)
        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        sidebar.set_size_request(230, -1)
        for edge in ('top', 'bottom', 'start', 'end'):
            getattr(sidebar, 'set_margin_' + edge)(16)
        self.search = Gtk.SearchEntry(placeholder_text='Find a note')
        self.search.connect('search-changed', lambda *_: self.refresh_notes())
        sidebar.append(self.search)
        self.list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        self.list.add_css_class('boxed-list')
        self.list.connect('row-selected', self.select_note)
        scroll = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        scroll.set_child(self.list)
        sidebar.append(scroll)
        notes.append(sidebar)
        notes.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))
        editor = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, hexpand=True)
        self.buffer = Gtk.TextBuffer()
        self.buffer.connect('changed', self.changed)
        self.text = Gtk.TextView(buffer=self.buffer, wrap_mode=Gtk.WrapMode.WORD_CHAR,
            top_margin=28, bottom_margin=28, left_margin=28, right_margin=28)
        self.text.add_css_class('document')
        text_scroll = Gtk.ScrolledWindow(vexpand=True)
        text_scroll.set_child(self.text)
        editor.append(text_scroll)
        self.status = Gtk.Label(label='Saved on this device', xalign=0, margin_start=28, margin_bottom=16)
        self.status.add_css_class('dim-label')
        editor.append(self.status)
        notes.append(editor)
        self.stack.add_titled_with_icon(notes, 'notes', 'Notes', 'saffroncore-notes')
        tasks = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18, margin_top=30, margin_bottom=30, margin_start=36, margin_end=36)
        heading = Gtk.Label(label='One thing at a time.', xalign=0)
        heading.add_css_class('title-1')
        tasks.append(heading)
        self.task_entry = Gtk.Entry(placeholder_text='Add a task, then press Enter')
        self.task_entry.connect('activate', self.add_task)
        tasks.append(self.task_entry)
        self.tasks = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self.tasks.add_css_class('boxed-list')
        task_scroll = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        task_scroll.set_child(self.tasks)
        tasks.append(task_scroll)
        clear = Gtk.Button(label='Clear completed tasks', halign=Gtk.Align.START)
        clear.connect('clicked', lambda *_: self.clear_completed())
        tasks.append(clear)
        self.stack.add_titled_with_icon(tasks, 'tasks', 'Tasks', 'object-select-symbolic')
        self.refresh_tasks()
        self.refresh_notes()
        if self.data['notes']:
            self.list.select_row(self.list.get_row_at_index(0))
        elif not self.load_error:
            self.new_note()
        if self.load_error:
            self.text.set_editable(False)
            self.task_entry.set_sensitive(False)
            new.set_sensitive(False)
            self.status.set_text('Could not load notes. Original file was preserved.')
            dialog = Adw.AlertDialog(heading='Your notes were preserved', body=f'{self.load_error}\n\nFile: {self.path}')
            dialog.add_response('close', 'Close')
            dialog.present(self.window)
        self.window.present()

    def refresh_notes(self):
        self.loading = True
        while self.list.get_first_child():
            self.list.remove(self.list.get_first_child())
        query = self.search.get_text().casefold()
        for note in self.data['notes']:
            if query and query not in note['text'].casefold():
                continue
            row = Gtk.ListBoxRow()
            row.note = note
            title = (note['text'].strip().split('\n')[0] or 'Untitled note')[:60]
            row.set_child(Gtk.Label(label=title, xalign=0, ellipsize=3, margin_top=15, margin_bottom=15, margin_start=12, margin_end=12))
            self.list.append(row)
            if note is self.current:
                self.list.select_row(row)
        self.loading = False

    def select_note(self, _list, row):
        if self.loading or row is None:
            return
        self.current = row.note
        self.loading = True
        self.buffer.set_text(self.current['text'])
        self.loading = False

    def new_note(self):
        if self.load_error:
            return
        self.current = {'id': str(uuid.uuid4()), 'text': ''}
        self.data['notes'].insert(0, self.current)
        self.search.set_text('')
        self.refresh_notes()
        self.loading = True
        self.buffer.set_text('')
        self.loading = False
        self.stack.set_visible_child_name('notes')
        self.text.grab_focus()
        self.queue_save()

    def changed(self, *_):
        if self.loading or self.current is None or self.load_error:
            return
        self.current['text'] = self.buffer.get_text(*self.buffer.get_bounds(), True)
        self.queue_save()

    def queue_save(self):
        if self.pending:
            GLib.Source.remove(self.pending)
        self.status.set_text('Saving…')
        self.pending = GLib.timeout_add(500, self.save)

    def save(self):
        if self.pending:
            GLib.Source.remove(self.pending)
            self.pending = 0
        if self.load_error:
            return False
        temporary = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            with tempfile.NamedTemporaryFile(mode='w', dir=self.path.parent, delete=False) as stream:
                temporary = Path(stream.name)
                json.dump(self.data, stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            temporary.replace(self.path)
            self.status.set_text('Saved on this device')
            self.save_error = False
            self.refresh_notes()
        except OSError as error:
            self.save_error = True
            self.status.set_text('Not saved — ' + str(error))
            self.toast.add_toast(Adw.Toast.new('Could not save. Keep this window open and check available space.'))
        finally:
            if temporary:
                temporary.unlink(missing_ok=True)
        return False

    def add_task(self, *_):
        text = self.task_entry.get_text().strip()
        if not text or self.load_error:
            return
        self.data['tasks'].append({'text': text, 'done': False})
        self.task_entry.set_text('')
        self.refresh_tasks()
        self.queue_save()

    def refresh_tasks(self):
        while self.tasks.get_first_child():
            self.tasks.remove(self.tasks.get_first_child())
        for task in self.data['tasks']:
            check = Gtk.CheckButton(label=task['text'], active=task['done'], margin_top=13, margin_bottom=13, margin_start=15, margin_end=15)
            check.connect('toggled', lambda widget, item=task: self.toggle_task(item, widget.get_active()))
            self.tasks.append(check)

    def toggle_task(self, task, active):
        task['done'] = active
        self.queue_save()

    def clear_completed(self):
        if self.load_error:
            return
        self.data['tasks'] = [task for task in self.data['tasks'] if not task['done']]
        self.refresh_tasks()
        self.queue_save()

    def delete_note(self):
        if self.load_error or self.current is None:
            return
        note = self.current
        dialog = Adw.AlertDialog(heading='Delete this note?', body='This removes the local note. Export it first if you want to keep a copy.')
        dialog.add_response('keep', 'Keep note')
        dialog.add_response('delete', 'Delete')
        dialog.set_response_appearance('delete', Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response('keep')
        dialog.set_close_response('keep')
        def response(_dialog, answer):
            if answer != 'delete':
                return
            self.data['notes'].remove(note)
            self.current = None
            self.search.set_text('')
            self.refresh_notes()
            if self.data['notes']:
                self.list.select_row(self.list.get_row_at_index(0))
            else:
                self.new_note()
            self.queue_save()
        dialog.connect('response', response)
        dialog.present(self.window)

    def export_note(self):
        if self.load_error or self.current is None:
            return
        text = self.current['text']
        dialog = Gtk.FileDialog(title='Export note', initial_name='SaffronCore note.txt')
        def finished(source, result):
            try:
                file = source.save_finish(result)
                file.replace_contents(text.encode(), None, False, Gio.FileCreateFlags.PRIVATE, None)
                self.toast.add_toast(Adw.Toast.new('Note exported'))
            except GLib.Error as error:
                if not error.matches(Gtk.DialogError.quark(), Gtk.DialogError.DISMISSED):
                    self.toast.add_toast(Adw.Toast.new('Could not export: ' + error.message))
        dialog.save(self.window, None, finished)

    def close(self, *_):
        if self.load_error:
            return False
        self.save()
        return self.save_error


if __name__ == '__main__':
    Notes().run()
