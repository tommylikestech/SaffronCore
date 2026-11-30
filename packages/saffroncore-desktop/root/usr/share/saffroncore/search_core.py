"""Bounded local filename search and browser search URLs."""
from pathlib import Path
import os
import time
import unicodedata
import urllib.parse


def normalize(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', value).casefold() if not unicodedata.combining(c))


def rank(items, query, limit=8):
    query = normalize(query).strip()
    words = query.split()
    found = []
    for index, item in enumerate(items):
        title = normalize(item['title'])
        text = title + ' ' + normalize(item.get('detail', '') + ' ' + item.get('keywords', ''))
        if all(word in text for word in words):
            score = 0 if title == query else 1 if title.startswith(query) else 2 if query in title else 3
            found.append((score, index, item))
    return [item for _, _, item in sorted(found)[:limit]]


def find_files(home, query, cancelled=lambda: False, limit=8, budget=1.5):
    """Names only, no content reads, hidden folders, symlinks or disk-wide index."""
    home = Path(home).resolve()
    words = normalize(query).split()
    if len(query.strip()) < 2 or not words:
        return [], False
    start = time.monotonic()
    matches, count, partial = [], 0, False
    for directory, folders, files in os.walk(home, followlinks=False):
        relative = Path(directory).relative_to(home)
        folders[:] = sorted(name for name in folders if not name.startswith('.') and name not in ('node_modules', 'venv', '__pycache__')
                            and not (Path(directory) / name).is_symlink()) if len(relative.parts) < 6 else []
        for name in sorted(folders + files):
            if cancelled():
                return [], True
            count += 1
            if count > 20000 or time.monotonic() - start > budget:
                partial = True
                break
            if name.startswith('.') or not all(word in normalize(name) for word in words):
                continue
            path = Path(directory) / name
            if path.is_symlink():
                continue
            matches.append({'title': name, 'detail': str(path.relative_to(home).parent), 'kind': 'File',
                            'path': str(path), 'icon': 'folder-symbolic' if path.is_dir() else 'text-x-generic-symbolic'})
        if partial:
            break
    return rank(matches, query, limit), partial


def web_url(query):
    return 'https://www.bing.com/search?' + urllib.parse.urlencode({'q': query})


def safe_web_url(value):
    try:
        url = urllib.parse.urlsplit(value)
        return url.scheme in ('https', 'http') and bool(url.hostname) and not url.username and not url.password and not any(ord(c) < 32 for c in value)
    except ValueError:
        return False
