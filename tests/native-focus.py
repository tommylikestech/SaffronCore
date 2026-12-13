#!/usr/bin/python3
"""Verify the running native desktop's real Focus and notification services."""
from pathlib import Path
import time,subprocess
from gi.repository import Gio
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
settings=Gio.Settings.new('org.gnome.shell.extensions.saffroncore')
notifications=Gio.Settings.new('org.gnome.desktop.notifications')
old={key:settings.get_value(key) for key in ('focus-until','focus-owns-banners','focus-previous-banners')}
banner=notifications.get_value('show-banners')
def modes():return subprocess.check_output(['makoctl','mode'],text=True)
def set_focus(seconds):
    settings.set_int64('focus-until',int(time.time())+seconds);Gio.Settings.sync();time.sleep(.3)
def quiet(expected):assert ('saffroncore-quiet' in modes())==expected,modes()
try:
    assert not settings.get_int64('focus-until'),'Use inactive Focus in the disposable account'
    subprocess.run(['makoctl','mode','-a','qa-retained-mode'],check=True,stdout=subprocess.DEVNULL)
    notifications.set_boolean('show-banners',True);Gio.Settings.sync()
    set_focus(2);quiet(True)
    time.sleep(3);quiet(False)
    assert notifications.get_boolean('show-banners')
    assert 'qa-retained-mode' in modes()
    set_focus(60);quiet(True)
    notifications.set_boolean('show-banners',True);Gio.Settings.sync();time.sleep(.4)
    quiet(False)
    assert settings.get_int64('focus-until')==0
    notifications.set_boolean('show-banners',False);Gio.Settings.sync()
    set_focus(1);time.sleep(2)
    quiet(True) # Expiry preserves an already quiet user setting.
    print('PASS: real Focus expiry restores prior banners, explicit user choice wins, unrelated notification mode retained, prior quiet setting preserved')
finally:
    for key,value in old.items():settings.set_value(key,value)
    notifications.set_value('show-banners',banner);Gio.Settings.sync()
    subprocess.run(['makoctl','mode','-r','qa-retained-mode'],check=True,stdout=subprocess.DEVNULL)
