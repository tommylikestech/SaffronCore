"""One bounded artwork helper at a time, reusing the existing validated decoder."""
import re
from pathlib import Path
from gi.repository import Gio, GLib

class Artwork:
    def __init__(self, changed):
        self.changed = changed
        self.url = self.path = ''
        self.process = None
        self.closed = False

    def set(self, url):
        if self.closed or self.url == url:
            return
        self.url, self.path = url, ''
        if self.process:
            self.process.force_exit()
        else:
            self.start()

    def start(self):
        url = self.url
        if self.closed or not re.match(r'^(https|file)://',url) or len(url)>2048:
            return
        try:
            self.process = Gio.Subprocess.new(['/usr/bin/python3','/usr/share/saffroncore/media_artwork.py',url],
                Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE)
        except GLib.Error:
            return
        def done(child,result):
            self.process = None
            try:
                _, output, _ = child.communicate_utf8_finish(result)
                if not self.closed and self.url == url and child.get_successful():
                    path = Path(output.strip())
                    folder = Path(GLib.get_user_runtime_dir())/'saffroncore-artwork'
                    if path.parent == folder and re.fullmatch(r'[a-f0-9]{64}\.png',path.name):
                        self.path = str(path)
                        self.changed()
            except (GLib.Error, ValueError):
                pass
            if not self.closed and self.url != url:
                self.start()
        self.process.communicate_utf8_async(None,None,done)

    def close(self):
        self.closed = True
        if self.process:
            self.process.force_exit()
