"""Bounded asynchronous CLI adapters for established local hardware services.

No shell evaluation; fixed locale for machine-readable service output.
GPL-3.0-or-later, SaffronCore Project 2026.
"""
from gi.repository import Gio, GLib


class Commands:
    def __init__(self, maximum=4):
        self.maximum = maximum
        self.jobs = set()
        self.closed = False

    def run(self, argv, done, limit=32768, timeout=5):
        if self.closed:
            return False
        if len(self.jobs) >= self.maximum:
            GLib.idle_add(lambda: (done(None, 'The service is busy. Try again.') if not self.closed else None, False)[1])
            return False
        launcher = Gio.SubprocessLauncher.new(Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE)
        launcher.setenv('LC_ALL', 'C', True)
        try:
            process = launcher.spawnv(argv)
        except GLib.Error as error:
            message = error.message
            GLib.idle_add(lambda: (done(None, message) if not self.closed else None, False)[1])
            return False
        job = _Job(self, process, done, limit, timeout)
        self.jobs.add(job)
        job.start()
        return True

    def close(self):
        self.closed = True
        for job in tuple(self.jobs):
            job.stop('The view was closed.')


class _Job:
    def __init__(self, owner, process, done, limit, timeout):
        self.owner, self.process, self.done = owner, process, done
        self.limit, self.timeout = limit, timeout
        self.cancel = Gio.Cancellable()
        self.buffers = [bytearray(), bytearray()]
        self.eof = [False, False]
        self.waited = self.finished = False
        self.error = ''
        self.timer = 0

    def start(self):
        def expired():
            self.timer = 0
            self.stop('The service did not respond in time.')
            return False
        self.timer = GLib.timeout_add(int(self.timeout*1000), expired)
        self.read(self.process.get_stdout_pipe(), 0)
        self.read(self.process.get_stderr_pipe(), 1)
        self.process.wait_async(None, self.exited)

    def read(self, stream, index):
        def received(source, result):
            try:
                part = source.read_bytes_finish(result).get_data()
            except GLib.Error:
                self.eof[index] = True
                self.stop(self.error or 'Could not read the service response.')
                self.finish()
                return
            if not part:
                self.eof[index] = True
                self.finish()
                return
            if sum(map(len, self.buffers)) + len(part) > self.limit:
                self.eof[index] = True
                self.stop('The service response exceeded the size limit.')
                self.finish()
                return
            self.buffers[index].extend(part)
            self.read(source, index)
        stream.read_bytes_async(8192, GLib.PRIORITY_DEFAULT, self.cancel, received)

    def stop(self, message):
        if not self.error:
            self.error = message
        self.cancel.cancel()
        if not self.waited:
            self.process.force_exit()

    def exited(self, process, result):
        try:
            process.wait_finish(result)
        except GLib.Error:
            self.error = self.error or 'The service process failed.'
        self.waited = True
        self.finish()

    def finish(self):
        if self.finished or not self.waited or not all(self.eof):
            return
        self.finished = True
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
        self.owner.jobs.discard(self)
        if self.owner.closed:
            return
        if self.error:
            self.done(None, self.error)
        elif self.process.get_successful():
            self.done(self.buffers[0].decode('utf-8', errors='replace'), '')
        else:
            self.done(None, self.buffers[1].decode('utf-8', errors='replace')[:400].strip()
                      or 'The service did not accept the change.')
