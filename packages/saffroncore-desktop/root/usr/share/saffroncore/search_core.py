"""Bounded filename search and explicit, read-only web-result retrieval."""
from pathlib import Path
import os
import re
import time
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET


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


class SecureRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlsplit(newurl).scheme != 'https':
            raise ValueError('The search provider redirected to an insecure address.')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def parse_results(data):
    if len(data) > 2 * 1024 * 1024 or b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper():
        raise ValueError('The search provider returned an unsupported response.')
    root = ET.fromstring(data)
    if root.tag != 'rss':
        raise ValueError('The search provider did not return results. Try opening the search in your browser.')
    results, seen = [], set()
    for item in root.findall('./channel/item')[:20]:
        url = (item.findtext('link') or '').strip()
        if not safe_web_url(url) or url in seen:
            continue
        seen.add(url)
        clean = lambda text: re.sub(r'\s+', ' ', re.sub(r'<[^>]*>', '', text or '')).strip()
        title = clean(item.findtext('title'))[:200]
        if title:
            results.append({'title': title, 'detail': clean(item.findtext('description'))[:400],
                            'url': url, 'domain': urllib.parse.urlsplit(url).hostname, 'kind': 'Web', 'icon': 'web-browser-symbolic'})
    return results[:8]


def search_web(query):
    # Only called after an explicit Web search. No background suggestions or keys.
    url = 'https://www.bing.com/search?' + urllib.parse.urlencode({'format': 'rss', 'q': query[:500]})
    request = urllib.request.Request(url, headers={'Accept': 'application/rss+xml, application/xml', 'User-Agent': 'SaffronCore/1.3'})
    with urllib.request.build_opener(SecureRedirects()).open(request, timeout=15) as response:
        data = response.read(2 * 1024 * 1024 + 1)
    return parse_results(data)
