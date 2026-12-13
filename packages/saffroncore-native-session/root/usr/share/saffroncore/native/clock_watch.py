"""Refresh libc's cached zone after an atomic system time-zone change."""
import logging,time
from gi.repository import Gio,GLib


class TimezoneWatch:
    def __init__(self,changed):
        self.changed=changed;self.monitor=None;self.pending=0;self.closed=False
        time.tzset()
        try:
            # timedated replaces /etc/localtime atomically. Watching the parent
            # survives replacement of the symlink and ignores other /etc files.
            self.monitor=Gio.File.new_for_path('/etc').monitor_directory(Gio.FileMonitorFlags.WATCH_MOVES,None)
            self.monitor.set_rate_limit(200);self.monitor.connect('changed',self.event)
        except GLib.Error:logging.warning('System time-zone notifications are unavailable')

    def event(self,_monitor,file,other,_event):
        if self.closed or self.pending or not any(p and p.get_basename()=='localtime' for p in (file,other)):return
        def apply():
            self.pending=0
            if not self.closed:time.tzset();self.changed()
            return False
        self.pending=GLib.idle_add(apply)

    def close(self):
        self.closed=True
        if self.pending:GLib.source_remove(self.pending);self.pending=0
        if self.monitor:self.monitor.cancel();self.monitor=None
