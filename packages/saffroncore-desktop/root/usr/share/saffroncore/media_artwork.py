"""Unprivileged, bounded MPRIS artwork decoder. No shell commands or persistent service."""
import hashlib
import os
from pathlib import Path
import resource
import signal
import stat
import sys
import urllib.parse
import urllib.request

LIMIT = 4 * 1024 * 1024


def validate_url(value):
    if len(value) > 4096 or any(ord(c) < 32 for c in value):
        raise ValueError('Invalid artwork URL')
    url = urllib.parse.urlsplit(value)
    if url.username or url.password or url.fragment:
        raise ValueError('Artwork credentials and fragments are not supported')
    if url.scheme == 'https' and url.hostname:
        return url
    if url.scheme == 'file' and not url.netloc and not url.query:
        return url
    raise ValueError('Only local files and HTTPS artwork are supported')


class Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, newurl):
        if validate_url(newurl).scheme != 'https':
            raise ValueError('Unsafe artwork redirect')
        return super().redirect_request(request, response, code, message, headers, newurl)


def read_artwork(value):
    url = validate_url(value)
    if url.scheme == 'file':
        path = Path(urllib.request.url2pathname(url.path)).resolve(strict=True)
        # Only regular files belonging to the user, or installed shared artwork.
        descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        with os.fdopen(descriptor, 'rb') as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > LIMIT:
                raise ValueError('Not a bounded regular image')
            if info.st_uid != os.getuid() and not path.is_relative_to('/usr/share'):
                raise ValueError('Not user artwork')
            data = stream.read(LIMIT + 1)
    else:
        # No environment proxy, cookies, bearer tokens or authenticated requests.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), Redirects())
        request = urllib.request.Request(value, headers={'User-Agent': 'SaffronCore-Artwork/2.1', 'Accept': 'image/png,image/jpeg'})
        with opener.open(request, timeout=5) as response:
            data = response.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError('Artwork exceeds 4 MiB')
    return data


def decode(data, destination):
    import gi
    gi.require_version('GdkPixbuf', '2.0')
    from gi.repository import GdkPixbuf
    # Do not interpret remote SVG, animations, scripts or arbitrary document types.
    kind = 'png' if data.startswith(b'\x89PNG\r\n\x1a\n') else 'jpeg' if data.startswith(b'\xff\xd8\xff') else None
    if not kind:
        raise ValueError('Unsupported artwork format')
    loader = GdkPixbuf.PixbufLoader.new_with_type(kind)
    def dimensions(loader, width, height):
        ratio = min(96 / max(1, width), 96 / max(1, height), 1)
        loader.set_size(max(1, round(width * ratio)), max(1, round(height * ratio)))
    loader.connect('size-prepared', dimensions)
    loader.write(data)
    loader.close()
    image = loader.get_pixbuf()
    if image is None or image.get_width() > 96 or image.get_height() > 96:
        raise ValueError('Unexpected decoded size')
    temporary = destination.with_suffix('.tmp')
    try:
        image.savev(str(temporary), 'png', [], [])
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def main(value):
    signal.alarm(10)
    resource.setrlimit(resource.RLIMIT_AS, (384 * 1024**2, 384 * 1024**2))
    resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
    resource.setrlimit(resource.RLIMIT_FSIZE, (LIMIT, LIMIT))
    os.umask(0o077)
    runtime = Path(os.environ.get('XDG_RUNTIME_DIR', '/run/user/' + str(os.getuid())))
    info = runtime.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError('Unsafe runtime directory')
    folder = runtime / 'saffroncore-artwork'
    folder.mkdir(mode=0o700, exist_ok=True)
    info = folder.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError('Unsafe artwork cache')
    validate_url(value)
    target = folder / (hashlib.sha256(value.encode()).hexdigest() + '.png')
    if not target.is_file() or target.is_symlink():
        decode(read_artwork(value), target)
    target.touch()
    for old in sorted(folder.glob('*.png'), key=lambda p: p.stat().st_mtime, reverse=True)[8:]:
        if old != target:
            old.unlink()
    print(target)


if __name__ == '__main__':
    try:
        main(sys.argv[1])
    except Exception:
        sys.exit(1)
