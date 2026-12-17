#!/usr/bin/python3
"""Own one compositor lifetime and a private, preference-derived configuration.

SaffronCore Project, 2026. GPL-3.0-or-later. No firmware or account changes.
"""
import configparser
import os
from pathlib import Path
import signal
import subprocess
import tempfile
from gi.repository import Gio, GLib

BASE = Path(__file__).resolve().parent

def make_config(interface, touchpad, keyboard, typing, mouse, template):
    config = configparser.ConfigParser(interpolation=None)
    config.read_string(template)
    # This is session-local output, never the user's ~/.config/wayfire.ini.
    motion = interface.get_boolean('enable-animations')
    if motion:
        config['core']['plugins'] += ' animate'
    for section in ('vswitch', 'vswipe'):
        config[section]['duration'] = '220' if motion else '0'
    config['input'] = {
        'tap_to_click': str(touchpad.get_boolean('tap-to-click')).lower(),
        'natural_scroll': str(touchpad.get_boolean('natural-scroll')).lower(),
        'disable_touchpad_while_typing': str(touchpad.get_boolean('disable-while-typing')).lower(),
        'disable_touchpad_while_mouse': str(touchpad.get_string('send-events') == 'disabled-on-external-mouse').lower(),
        'left_handed_mode': str(mouse.get_boolean('left-handed')).lower(),
        'middle_emulation': str(mouse.get_boolean('middle-click-emulation')).lower(),
        'mouse_cursor_speed': str(mouse.get_double('speed')),
        'touchpad_cursor_speed': str(touchpad.get_double('speed')),
        'mouse_accel_profile': mouse.get_string('accel-profile'),
        'touchpad_accel_profile': touchpad.get_string('accel-profile'),
        'mouse_natural_scroll': str(mouse.get_boolean('natural-scroll')).lower(),
        'drag_lock': str(touchpad.get_boolean('tap-and-drag-lock')).lower(),
        'click_method': {'default':'default','none':'none','areas':'button-areas','fingers':'clickfinger'}[touchpad.get_string('click-method')],
        'cursor_theme': interface.get_string('cursor-theme'),
        'cursor_size': str(interface.get_int('cursor-size')),
        # GNOME stores an interval in milliseconds; Wayfire expects repeats/s.
        # Zero rate is the Wayland protocol's disabled-repeat state.
        'kb_repeat_rate': str(max(1, round(1000/max(1, typing.get_uint('repeat-interval'))))
                              if typing.get_boolean('repeat') else 0),
        'kb_repeat_delay': str(min(2147483647, typing.get_uint('delay'))),
    }
    two = touchpad.get_boolean('two-finger-scrolling-enabled')
    edge = touchpad.get_boolean('edge-scrolling-enabled')
    config['input']['scroll_method'] = 'default' if two and edge else ('two-finger' if two else ('edge' if edge else 'none'))
    config['saffroncore-input'] = {
        'touchpad_hand': touchpad.get_string('left-handed'),
        'touchpad_events': touchpad.get_string('send-events'),
        'tap_drag': str(touchpad.get_boolean('tap-and-drag')).lower(),
        'touchpad_middle': str(touchpad.get_boolean('middle-click-emulation')).lower(),
        'tap_map': touchpad.get_string('tap-button-map'),
    }
    sources = keyboard.get_value('sources').unpack()
    layouts, variants = [], []
    for kind, name in sources:
        if kind == 'xkb':
            layout, _, variant = name.partition('+')
            layouts.append(layout)
            variants.append(variant)
    if layouts:
        config['input']['xkb_layout'] = ','.join(layouts)
        config['input']['xkb_variant'] = ','.join(variants)
    config['input']['xkb_options'] = ','.join(keyboard.get_strv('xkb-options'))
    return config

def main():
    runtime = Path(os.environ['XDG_RUNTIME_DIR'])/'saffroncore-native'
    runtime.mkdir(mode=0o700, exist_ok=True)
    if runtime.is_symlink() or runtime.stat().st_uid != os.getuid():
        raise RuntimeError('Invalid native session runtime directory')
    runtime.chmod(0o700)
    os.environ['_WAYFIRE_SOCKET'] = str(runtime/'wayfire.sock')
    os.environ['SAFFRONCORE_SESSION_PID'] = str(os.getpid())
    interface = Gio.Settings.new('org.gnome.desktop.interface')
    touchpad = Gio.Settings.new('org.gnome.desktop.peripherals.touchpad')
    mouse = Gio.Settings.new('org.gnome.desktop.peripherals.mouse')
    keyboard = Gio.Settings.new('org.gnome.desktop.input-sources')
    typing = Gio.Settings.new('org.gnome.desktop.peripherals.keyboard')
    config_path = runtime/'wayfire.ini'
    # Keep the running compositor's template stable across package upgrades.
    # Newly installed plugins/metadata take effect on the next login.
    template = (BASE/'wayfire.ini').read_text()

    def write_config(*_):
        with tempfile.NamedTemporaryFile(mode='w', dir=runtime, delete=False) as stream:
            make_config(interface, touchpad, keyboard, typing, mouse, template).write(stream)
        os.replace(stream.name, config_path)
    pending_write = 0
    def schedule_write(*_):
        nonlocal pending_write
        if pending_write:
            return
        def flush():
            nonlocal pending_write
            pending_write = 0
            write_config()
            return GLib.SOURCE_REMOVE
        pending_write = GLib.idle_add(flush)
    write_config()
    for settings in (interface, touchpad, keyboard, typing, mouse):
        settings.connect('changed', schedule_write)
    # Native clients that do not read GSettings inherit the compositor's size.
    os.environ['XCURSOR_THEME'] = interface.get_string('cursor-theme')
    os.environ['XCURSOR_SIZE'] = str(interface.get_int('cursor-size'))
    process = subprocess.Popen(['wayfire', '-c', str(config_path)])
    loop = GLib.MainLoop()
    GLib.child_watch_add(GLib.PRIORITY_DEFAULT, process.pid, lambda *_: loop.quit())
    for sig in (signal.SIGTERM, signal.SIGINT):
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sig, lambda: (process.terminate(), False)[1])
    try:
        loop.run()
    finally:
        if pending_write:
            GLib.source_remove(pending_write)
        # The session's startup supervisor cleans up its own agents on disconnect.
        # Do not kill other user sessions, applications or GNOME services here.
        config_path.unlink(missing_ok=True)

if __name__ == '__main__':
    main()
