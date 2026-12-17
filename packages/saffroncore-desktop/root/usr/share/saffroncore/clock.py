#!/usr/bin/python3
"""Time, calendar and timers for the native desktop."""
from datetime import datetime, timedelta
import math
import sys
import time

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gio, GLib, Gtk


def duration(seconds):
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f'{hours:02d}∶{minutes:02d}∶{seconds:02d}'


class Clock(Adw.Application):
    def __init__(self):
        super().__init__(application_id='org.saffroncore.Clock', flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.window = self.deadline = self.started = None
        self.elapsed = 0
        self.source = 0
        self.connect('command-line', self.command)

    def command(self, _app, command):
        self.activate()
        if '--calendar' in command.get_arguments():
            self.stack.set_visible_child_name('calendar')
        return 0

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.window = Adw.ApplicationWindow(application=self, title='SaffronCore Clock',
                                            default_width=478, default_height=510)
        view = Adw.ToolbarView()
        self.window.set_content(view)
        header = Adw.HeaderBar()
        view.add_top_bar(header)
        self.stack = Adw.ViewStack()
        header.set_title_widget(Adw.ViewSwitcher(stack=self.stack))
        view.set_content(self.stack)
        def panel(page, name, icon):
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16,
                          margin_start=24, margin_end=24, margin_top=20, margin_bottom=20,
                          valign=Gtk.Align.CENTER)
            self.stack.add_titled_with_icon(box, page, name, icon)
            return box
        clock = panel('calendar', 'Clock', 'preferences-system-time-symbolic')
        self.wall = Gtk.Label(css_classes=['title-1','numeric'])
        clock.append(self.wall)
        clock.append(Gtk.Calendar())
        settings = Gtk.Button(label='Date & time settings', halign=Gtk.Align.CENTER)
        settings.connect('clicked', lambda *_: Gio.Subprocess.new(
            ['/usr/bin/saffroncore-welcome', '--device-panel', 'system/datetime'], Gio.SubprocessFlags.NONE))
        clock.append(settings)

        timer = panel('timer', 'Timer', 'alarm-symbolic')
        self.count = Gtk.Label(css_classes=['title-1','numeric'])
        timer.append(self.count)
        self.mode = Gtk.DropDown.new_from_strings(['Countdown · minutes and seconds', 'Alarm · hour and minute (24-hour)'])
        timer.append(self.mode)
        row = Gtk.Box(spacing=10, halign=Gtk.Align.CENTER)
        self.first = Gtk.SpinButton.new_with_range(0, 999, 1)
        self.second = Gtk.SpinButton.new_with_range(0, 59, 1)
        self.first.set_value(5)
        row.append(self.first)
        row.append(Gtk.Label(label='∶'))
        row.append(self.second)
        timer.append(row)
        self.mode.connect('notify::selected', self.set_mode)
        self.timer_button = Gtk.Button(label='Start', css_classes=['suggested-action'])
        self.timer_button.connect('clicked', self.timer)
        timer.append(self.timer_button)
        timer.append(Gtk.Label(label='Keep Clock open for this reminder. You can minimize it.', wrap=True,
                               css_classes=['caption','dim-label']))

        watch = panel('stopwatch', 'Stopwatch', 'stopwatch-symbolic')
        self.counter = Gtk.Label(css_classes=['title-1','numeric'])
        watch.append(self.counter)
        self.start = Gtk.Button(label='Start', css_classes=['suggested-action'])
        self.start.connect('clicked', self.toggle)
        watch.append(self.start)
        reset = Gtk.Button(label='Reset')
        reset.connect('clicked', self.reset)
        watch.append(reset)
        self.window.connect('close-request', self.close)
        self.tick()
        self.source = GLib.timeout_add_seconds(1, self.tick)
        self.window.present()

    def set_mode(self, *_):
        alarm = self.mode.get_selected()
        self.first.set_range(0, 23 if alarm else 999)
        self.first.set_value(datetime.now().hour if alarm else 5)
        self.second.set_value(datetime.now().minute if alarm else 0)
        self.count.set_label('')

    def timer(self, *_):
        if self.deadline is None:
            a, b = self.first.get_value_as_int(), self.second.get_value_as_int()
            if self.mode.get_selected():
                now = datetime.now()
                target = now.replace(hour=a, minute=b, second=0, microsecond=0)
                if target <= now:
                    target += timedelta(days=1)
                self.deadline = target.timestamp()
            elif a or b:
                self.deadline = time.time()+a*60+b
            else:
                self.count.set_label('Choose a duration')
                return
            self.timer_button.set_label('Cancel')
            self.tick()
        else:
            self.deadline = None
            self.count.set_label('')
            self.timer_button.set_label('Start')
        for item in (self.first, self.second, self.mode):
            item.set_sensitive(self.deadline is None)

    def toggle(self, *_):
        if self.started is None:
            self.started = time.monotonic()
            self.start.set_label('Pause')
        else:
            self.elapsed += time.monotonic()-self.started
            self.started = None
            self.start.set_label('Resume')
        self.tick()

    def reset(self, *_):
        self.started = None
        self.elapsed = 0
        self.start.set_label('Start')
        self.tick()

    def tick(self):
        self.wall.set_label(datetime.now().astimezone().strftime('%H∶%M∶%S  %Z'))
        self.counter.set_label(duration(self.elapsed+(time.monotonic()-self.started if self.started else 0)))
        if self.deadline is not None:
            left = math.ceil(self.deadline-time.time())
            if left > 0:
                self.count.set_label(duration(left))
            else:
                self.timer()
                self.count.set_label('Time’s up')
                notice = Gio.Notification.new('SaffronCore Clock')
                notice.set_body('Alarm' if self.mode.get_selected() else 'Timer finished')
                self.send_notification('timer', notice)
                self.window.error_bell()
        return True

    def close(self, *_):
        if self.deadline:
            dialog = Adw.AlertDialog(heading='Cancel the reminder and quit?',
                                     body='Minimize Clock to keep the reminder active.')
            dialog.add_response('cancel','Keep running')
            dialog.add_response('quit','Cancel and quit')
            dialog.set_close_response('cancel')
            dialog.set_default_response('cancel')
            def respond(_, response):
                if response == 'quit':
                    self.deadline = None
                    self.window.close()
            dialog.connect('response', respond)
            dialog.present(self.window)
            return True
        if self.source:
            GLib.source_remove(self.source)
            self.source = 0
        return False


if __name__ == '__main__':
    raise SystemExit(Clock().run(sys.argv))
