"""Bounded wlroots display settings and confirmed, per-user persistence.

GPL-3.0-or-later, SaffronCore Project 2026. No privileged or firmware operations.
"""
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile

LIMIT = 1024 * 1024
TRANSFORMS = ('normal', '90', '180', '270', 'flipped', 'flipped-90', 'flipped-180', 'flipped-270')
CONFIG = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home()/'.config')))/'saffroncore/native-displays.json'


def command(arguments):
    # A temporary file bounds Python memory even if an external command misbehaves.
    with tempfile.TemporaryFile() as output:
        result = subprocess.run(['wlr-randr', *arguments], stdout=output,
                                stderr=subprocess.STDOUT, timeout=5, check=False)
        output.seek(0)
        raw = output.read(LIMIT+1)
    if len(raw) > LIMIT:
        raise ValueError('Display response exceeds the size limit')
    text = raw.decode('utf-8', errors='replace')
    if result.returncode:
        raise RuntimeError(text.strip()[:500] or 'The compositor rejected the display change')
    return text


def integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError('Invalid display dimensions or position')
    return value


def number(value, low, high):
    if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError('Invalid display scale or refresh rate')
    return float(value)


def mode(value):
    return {'width': integer(value['width'], 1, 32768),
            'height': integer(value['height'], 1, 32768),
            'refresh': round(number(value['refresh'], 0, 1000)*1000)}


def snapshot():
    raw = json.loads(command(['--json']))
    if not isinstance(raw, list) or not 1 <= len(raw) <= 16:
        raise ValueError('No supported display configuration was reported')
    result = []
    for item in raw:
        name = item['name']
        if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', name):
            raise ValueError('Unsupported display connector name')
        if type(item['enabled']) is not bool or len(item['modes']) > 512:
            raise ValueError('Invalid display information')
        modes = []
        current = preferred = None
        for entry in item['modes']:
            value = mode(entry)
            if value not in modes:
                modes.append(value)
            if entry.get('current'):
                current = value
            if entry.get('preferred'):
                preferred = value
        if item['enabled'] and current is None:
            raise ValueError('The active display mode is unavailable')
        transform = item.get('transform', 'normal')
        if transform not in TRANSFORMS:
            raise ValueError('Unsupported display orientation')
        position = item.get('position', {'x': 0, 'y': 0})
        identity = [str(item.get(key) or '')[:256] for key in ('make', 'model', 'serial')]
        result.append({'name': name, 'identity': identity,
            'description': str(item.get('description') or name)[:256], 'modes': modes,
            'preferred': preferred or (modes[0] if modes else None),
            'enabled': item['enabled'], 'mode': current or preferred or (modes[0] if modes else None),
            'scale': number(item.get('scale', 1), .25, 8), 'transform': transform,
            'x': integer(position['x'], -32768, 32768), 'y': integer(position['y'], -32768, 32768),
            'adaptive_sync': bool(item.get('adaptive_sync', False))})
    if len({item['name'] for item in result}) != len(result):
        raise ValueError('Duplicate display connector')
    return sorted(result, key=lambda item: item['name'])


def layout(outputs):
    return [{key: copy.deepcopy(item[key]) for key in
             ('name', 'enabled', 'mode', 'scale', 'transform', 'x', 'y', 'adaptive_sync')}
            for item in outputs]


def identity(outputs):
    return [[item['name'], item['identity']] for item in outputs]


def digest(outputs):
    return hashlib.sha256(json.dumps(outputs, sort_keys=True).encode()).hexdigest()


def size(output):
    width, height = output['mode']['width'], output['mode']['height']
    if output['transform'] in ('90', '270', 'flipped-90', 'flipped-270'):
        width, height = height, width
    return int(width/output['scale']), int(height/output['scale'])


def validate(outputs, desired):
    if not isinstance(desired, list) or len(desired) != len(outputs):
        raise ValueError('The connected displays changed. Refresh and try again.')
    current = {item['name']: item for item in outputs}
    if {item.get('name') for item in desired} != set(current):
        raise ValueError('The connected displays changed. Refresh and try again.')
    result = copy.deepcopy(desired)
    for item in result:
        original = current[item['name']]
        if type(item['enabled']) is not bool or type(item['adaptive_sync']) is not bool:
            raise ValueError('Invalid display state')
        if item['adaptive_sync'] != original['adaptive_sync']:
            raise ValueError('Adaptive sync cannot be changed by this panel')
        if item['enabled'] and item['mode'] not in original['modes']:
            raise ValueError('The selected resolution is no longer available')
        number(item['scale'], .25, 8)
        integer(item['x'], -32768, 32768); integer(item['y'], -32768, 32768)
        if item['transform'] not in TRANSFORMS:
            raise ValueError('Unsupported display orientation')
    active = [item for item in result if item['enabled']]
    if not active:
        raise ValueError('Keep at least one display enabled')
    rectangles = [(item['x'], item['y'], *size(item)) for item in active]
    if any(width < 320 or height < 240 for _, _, width, height in rectangles):
        raise ValueError('Choose a scale that leaves at least 320 × 240 logical pixels')
    neighbours = {index: set() for index in range(len(active))}
    for i, (x, y, width, height) in enumerate(rectangles):
        for j, (xx, yy, ww, hh) in enumerate(rectangles[:i]):
            overlap_x = min(x+width, xx+ww)-max(x, xx)
            overlap_y = min(y+height, yy+hh)-max(y, yy)
            if overlap_x > 0 and overlap_y > 0:
                raise ValueError('Displays cannot overlap. Adjust their positions; mirroring is not available yet.')
            if (overlap_x == 0 and overlap_y > 0) or (overlap_y == 0 and overlap_x > 0):
                neighbours[i].add(j); neighbours[j].add(i)
    reached, pending = set(), [0]
    while pending:
        item = pending.pop()
        if item not in reached:
            reached.add(item); pending.extend(neighbours[item]-reached)
    if len(reached) != len(active):
        raise ValueError('Displays must touch along an edge so the pointer can move between them')
    return sorted(result, key=lambda item: item['name'])


def arguments(desired):
    result = []
    for item in desired:
        result += ['--output', item['name'], '--on' if item['enabled'] else '--off']
        if item['enabled']:
            chosen = item['mode']
            # Virtual outputs can advertise only their current size with no
            # refresh rate. wlr-randr rejects an explicit 0 Hz rate; use that
            # compositor-provided size, never an arbitrary user timing string.
            mode_args = ['--custom-mode', f"{chosen['width']}x{chosen['height']}"] if not chosen['refresh'] else [
                '--mode', f"{chosen['width']}x{chosen['height']}@{chosen['refresh']/1000:.3f}Hz"]
            result += [*mode_args,
                       '--scale', str(item['scale']), '--transform', item['transform'],
                       '--pos', f"{item['x']},{item['y']}"]
    return result


def apply(desired, dryrun=False):
    command((['--dryrun'] if dryrun else [])+arguments(desired))


def matches(outputs, desired):
    actual = {item['name']: item for item in layout(outputs)}
    if set(actual) != {item['name'] for item in desired}:
        return False
    for item in desired:
        other = actual[item['name']]
        if other['enabled'] != item['enabled']:
            return False
        if item['enabled'] and any(other[key] != item[key] for key in
                                   ('mode', 'transform', 'x', 'y', 'adaptive_sync')):
            return False
        if item['enabled'] and abs(other['scale']-item['scale']) > .001:
            return False
    return True


def defaults(outputs):
    result = layout(outputs)
    by_name = {item['name']: item for item in result}
    right = 0
    for original in sorted(outputs, key=lambda item: (not item['enabled'], item['x'], item['y'], item['name'])):
        item = by_name[original['name']]
        item.update(enabled=original['preferred'] is not None, mode=original['preferred'],
                    scale=1.0, transform='normal', x=right, y=0)
        if item['enabled']:
            right += size(item)[0]
    return result


def rollback(before):
    now = snapshot()
    if identity(now) == identity(before):
        desired = layout(before)
    else:
        # A cable may have been unplugged during preview. Do not turn off a new
        # monitor or apply the old monitor's modes to a replacement on that port.
        desired = defaults(now)
        previous = {item['name']: item for item in before}
        right = 0
        for item in desired:
            old = previous.get(item['name'])
            current = next(row for row in now if row['name'] == item['name'])
            if old and old['identity'] == current['identity'] and old['mode'] in current['modes']:
                item.update(mode=old['mode'], scale=old['scale'], transform=old['transform'])
            item.update(x=right, y=0)
            if item['enabled']:
                right += size(item)[0]
    try:
        apply(desired)
        if not matches(snapshot(), desired):
            raise RuntimeError('Previous display settings could not be restored')
    except Exception:
        apply(defaults(snapshot()))
        raise RuntimeError('Previous settings could not be restored; automatic display defaults were requested') from None


def read_saved():
    try:
        # An unusual user-owned file must not block login (for example a FIFO),
        # and a symlink must not turn confirmation into an unrelated-file edit.
        fd = os.open(CONFIG, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    except OSError as error:
        raise ValueError('Saved display settings could not be read safely; they were preserved') from error
    with os.fdopen(fd, 'rb') as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError('Saved display settings are not a regular file; they were preserved')
        data = stream.read(65537)
    if len(data) > 65536:
        raise ValueError('Saved display settings exceed the size limit')
    value = json.loads(data)
    if not isinstance(value, dict) or type(value.get('version')) is not int or value['version'] != 1:
        raise ValueError('Saved display settings use an unsupported format; they were preserved')
    return value


def save(outputs, desired):
    value = read_saved() or {}
    value.update(version=1, identity=identity(outputs), outputs=desired)
    encoded = json.dumps(value, separators=(',', ':'))
    if len(encoded.encode()) > 65536:
        raise ValueError('Saved display settings exceed the size limit')
    CONFIG.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    filename = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', dir=CONFIG.parent, delete=False) as stream:
            filename = stream.name
            stream.write(encoded)
            stream.flush(); os.fsync(stream.fileno())
        os.replace(filename, CONFIG)
    finally:
        if filename and os.path.exists(filename):
            os.unlink(filename)


def restore_saved():
    saved = read_saved()
    if not saved:
        return False
    before = snapshot()
    if saved.get('identity') != identity(before):
        return False
    desired = validate(before, saved['outputs'])
    try:
        apply(desired, dryrun=True)
        apply(desired)
        if not matches(snapshot(), desired):
            raise RuntimeError('Saved display settings were not accepted')
    except Exception:
        rollback(before)
        raise
    return True
