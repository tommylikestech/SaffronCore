"""Bounded background decoding. Only the latest request per surface is delivered."""
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
import itertools
from pathlib import Path
import stat
import gi
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import GdkPixbuf, GLib

class WallpaperLoader:
    MAX_PENDING = 16
    CACHE_BYTES = 32 * 1024 * 1024
    MAX_SOURCE_BYTES = 64 * 1024 * 1024
    MAX_SOURCE_PIXELS = 64_000_000
    MAX_OUTPUT_PIXELS = 36_000_000

    def __init__(self):
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='native-wallpaper')
        self._pending = OrderedDict()
        self._wanted = {}
        self._tokens = itertools.count()
        self._cache = OrderedDict()
        self._cache_bytes = 0
        self._busy = False
        self.closed = False

    def load(self, target, filename, width, height, ready):
        if self.closed:
            return False
        self.cancel(target)
        if len(self._pending) >= self.MAX_PENDING:
            ready(None)
            return False
        token = next(self._tokens)
        self._wanted[target] = (token, ready)
        self._pending[target] = (token, filename, width, height)
        self._start()
        return True

    def cancel(self, target):
        self._pending.pop(target, None)
        self._wanted.pop(target, None)

    def cancel_all(self):
        self._pending.clear()
        self._wanted.clear()

    def _start(self):
        if self.closed or self._busy or not self._pending:
            return
        target, (token, filename, width, height) = self._pending.popitem(last=False)
        self._busy = True
        future = self._pool.submit(self._decode, filename, width, height)
        future.add_done_callback(lambda result: GLib.idle_add(self._complete, target, token, result))

    def _decode(self, filename, width, height):
        try:
            if width <= 0 or height <= 0 or width * height > self.MAX_OUTPUT_PIXELS:
                return None
            path = Path(filename)
            info = path.stat()
            if not stat.S_ISREG(info.st_mode) or info.st_size > self.MAX_SOURCE_BYTES:
                return None
            key = (str(path), info.st_ino, info.st_mtime_ns, info.st_size, width, height)
            if key in self._cache:
                self._cache.move_to_end(key)
                return self._cache[key]
            _format, source_width, source_height = GdkPixbuf.Pixbuf.get_file_info(str(path))
            if source_width <= 0 or source_height <= 0 or source_width * source_height > self.MAX_SOURCE_PIXELS:
                return None
            pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), width, height, True)
            size = pixbuf.get_byte_length()
            if size <= self.CACHE_BYTES:
                self._cache[key] = pixbuf
                self._cache_bytes += size
                while self._cache_bytes > self.CACHE_BYTES or len(self._cache) > 8:
                    _, old = self._cache.popitem(last=False)
                    self._cache_bytes -= old.get_byte_length()
            return pixbuf
        except (GLib.Error, OSError, TypeError, ValueError):
            return None

    def _complete(self, target, token, future):
        self._busy = False
        wanted = self._wanted.get(target)
        if not self.closed and wanted and wanted[0] == token:
            self._wanted.pop(target)
            try:
                pixbuf = future.result()
            except Exception:
                pixbuf = None
            try:
                wanted[1](pixbuf)
            finally:
                self._start()
        else:
            self._start()
        return GLib.SOURCE_REMOVE

    def close(self):
        self.closed = True
        self.cancel_all()
        self._pool.shutdown(wait=False, cancel_futures=True)
