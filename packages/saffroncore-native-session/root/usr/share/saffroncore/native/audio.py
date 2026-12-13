"""On-demand PipeWire/PulseAudio device controls for SaffronCore Home.

The session audio service owns routing, device permissions and persistence.
GPL-3.0-or-later, SaffronCore Project 2026.
"""
import json
import re
from gi.repository import Gio, GLib
from commands import Commands


def text(value, limit=120):
    return re.sub(r'[\x00-\x1f\x7f-\x9f]', ' ', value[:limit]) if isinstance(value, str) else ''


def devices(values):
    if not isinstance(values, list):
        raise ValueError('Unexpected audio device response')
    result = []
    for device in values[:32]:
        if not isinstance(device, dict):
            continue
        index, name = device.get('index'), device.get('name')
        if type(index) is not int or not 0 <= index < 2**32 or not isinstance(name, str) or name == 'auto_null':
            continue
        channels = device.get('volume', {})
        levels = [v.get('value', 0) for v in channels.values()] if isinstance(channels, dict) else []
        if not levels or len(levels) > 32 or any(type(v) is not int or not 0 <= v < 2**31 for v in levels):
            continue
        ports = []
        for port in device.get('ports', [])[:16]:
            key = port.get('name', '')
            if isinstance(key, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}', key):
                ports.append((key, text(port.get('description')) or key))
        result.append({'id':index, 'name':name[:256], 'title':text(device.get('description')) or text(name),
            'levels':levels, 'volume':round(max(levels)*100/65536), 'muted':device.get('mute') is True,
            'ports':ports, 'port':device.get('active_port')})
    return result


class Audio:
    def __init__(self, changed):
        self.changed = changed
        self.commands = Commands()
        self.closed = False
        self.epoch = 0
        self.refreshing = self.refresh_again = self.action_busy = False
        self.pending = {}
        self.cancel = Gio.Cancellable()
        self.query_error = self.action_error = ''
        self.available = False
        self.items = {'sink':[], 'source':[]}
        self.defaults = {'sink':'', 'source':''}
        self.monitor = None
        self.retry = self.refresh_timer = 0
        self.attempts = 0
        self.initial = GLib.idle_add(self.begin)

    def begin(self):
        self.initial = 0
        self.refresh()
        return False

    def emit(self):
        if not self.closed:
            self.changed()

    def selected(self, kind):
        return next((item for item in self.items[kind] if item['name']==self.defaults[kind]), None)

    @property
    def error(self):
        return self.action_error or self.query_error

    def refresh(self, user_requested=False):
        if self.closed:
            return
        if user_requested:
            self.action_error = ''
        if self.monitor is None and not self.retry:
            self.subscribe()
        if self.refreshing:
            self.refresh_again = True
            return
        self.refreshing = True
        self.emit()
        epoch = self.epoch
        received, errors = {}, []
        def completed(key, output, error):
            if self.closed or self.epoch != epoch:
                return
            try:
                if output is None:
                    raise ValueError(error)
                received[key] = json.loads(output)
            except (ValueError, TypeError) as failure:
                received[key] = None
                errors.append(str(failure))
            if len(received) != 3:
                return
            try:
                if errors:
                    raise ValueError(errors[0])
                self.items = {kind:devices(received[kind]) for kind in ('sink','source')}
                self.defaults = {kind:received['info'].get('default_'+kind+'_name', '') for kind in self.items}
                self.available = True
                self.query_error = ''
            except (ValueError, TypeError, AttributeError):
                self.available = False
                self.items = {'sink':[], 'source':[]}
                self.query_error = 'The audio service is unavailable. Check your devices and try Refresh.'
            self.refreshing = False
            self.emit()
            if self.refresh_again:
                self.refresh_again = False
                self.refresh()
        for key, arguments in (('info',['info']),('sink',['list','sinks']),('source',['list','sources'])):
            self.commands.run(['pactl','--format=json',*arguments],
                lambda output,error,k=key:completed(k,output,error), limit=512*1024)

    def queue_refresh(self):
        if self.closed or self.refresh_timer:
            return
        def later():
            self.refresh_timer = 0
            self.refresh()
            return False
        self.refresh_timer = GLib.timeout_add(120, later)

    def subscribe(self):
        if self.closed or self.monitor:
            return
        launcher = Gio.SubprocessLauncher.new(Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE)
        launcher.setenv('LC_ALL', 'C', True)
        try:
            process = launcher.spawnv(['pactl','subscribe'])
            self.monitor = process
            reader = Gio.DataInputStream.new(process.get_stdout_pipe())
            def received(stream, result):
                try:
                    line, length = stream.read_line_finish_utf8(result)
                    if self.closed or self.monitor is not process:
                        return
                    if line is None:
                        self.ended(process)
                        return
                    self.attempts = 0
                    if length < 4096 and re.search(r' on (sink|source|server)(?: #|$)', line):
                        self.queue_refresh()
                    stream.read_line_async(GLib.PRIORITY_DEFAULT, self.cancel, received)
                except GLib.Error:
                    self.ended(process)
            reader.read_line_async(GLib.PRIORITY_DEFAULT, self.cancel, received)
        except GLib.Error:
            self.ended(None)

    def ended(self, process):
        if self.closed or self.monitor is not process:
            return
        self.monitor = None
        if process:
            process.force_exit()
        self.available = False
        self.epoch += 1
        self.pending.clear()
        self.commands.close()
        self.commands = Commands()
        self.refreshing = self.refresh_again = self.action_busy = False
        self.query_error = 'The audio service disconnected. Trying to reconnect…'
        self.emit()
        if not self.retry and self.attempts < 3:
            self.attempts += 1
            def retry():
                self.retry = 0
                self.refresh()
                return False
            self.retry = GLib.timeout_add_seconds(self.attempts*2, retry)

    def action(self, kind, operation, identifier, value=None):
        if self.closed or kind not in self.items or not self.available:
            return
        item = next((item for item in self.items[kind] if item['id']==identifier), None)
        if not item:
            return
        if operation == 'volume':
            if not isinstance(value, (int,float)) or not 0 <= value <= 100:
                return
            maximum = max(item['levels'])
            target = round(value*65536/100)
            levels = [round(level*target/maximum) if maximum else target for level in item['levels']]
            args = [f'set-{kind}-volume',str(identifier),*map(str,levels)]
        elif operation == 'mute' and type(value) is bool:
            args = [f'set-{kind}-mute',str(identifier),'1' if value else '0']
        elif operation == 'default':
            args = [f'set-default-{kind}',str(identifier)]
        elif operation == 'port' and value in [name for name,_ in item['ports']]:
            args = [f'set-{kind}-port',str(identifier),value]
        else:
            return
        # At most eight categories, with the latest slider value per category.
        self.pending[(kind,operation)] = args
        self.send_next()

    def send_next(self):
        if not self.available:
            self.pending.clear()
            return
        if self.closed or self.action_busy or not self.pending:
            return
        key = next(iter(self.pending))
        args = self.pending.pop(key)
        self.action_busy = True
        self.action_error = ''
        self.emit()
        def finished(output, error):
            self.action_busy = False
            self.action_error = ('Could not change this audio setting: '+text(error, 220)) if output is None else ''
            self.queue_refresh()
            self.emit()
            self.send_next()
        self.commands.run(['pactl',*args], finished)

    def close(self):
        self.closed = True
        self.cancel.cancel()
        self.commands.close()
        self.pending.clear()
        for timer in (self.initial,self.retry,self.refresh_timer):
            if timer:
                GLib.source_remove(timer)
        if self.monitor:
            self.monitor.force_exit()
