"""Explicit account actions through AccountsService and its native polkit checks."""
import ctypes
import os
import pwd
import re
import threading
import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gio, GLib, Gtk

SERVICE = 'org.freedesktop.Accounts'
ROOT = '/org/freedesktop/Accounts'
USER = SERVICE + '.User'


def call(bus, path, interface, method, parameters=None):
    return bus.call_sync(SERVICE, path, interface, method, parameters, None,
                         Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION, 300000, None).unpack()


def properties(bus, path):
    return call(bus, path, 'org.freedesktop.DBus.Properties', 'GetAll', GLib.Variant('(s)', (USER,)))[0]


def protected_administrator(bus):
    paths = call(bus, ROOT, SERVICE, 'ListCachedUsers')[0]
    return any((p := properties(bus, path)).get('AccountType') == 1 and
               not p.get('Locked', True) and p.get('PasswordMode') == 0 for path in paths)


def create_standard(username, real_name):
    if not re.fullmatch(r'[a-z][a-z0-9_-]{0,30}', username) or username in ('root', 'nobody'):
        raise ValueError('Use a lowercase username starting with a letter, up to 31 characters.')
    if not real_name.strip() or len(real_name) > 80 or any(ord(c) < 32 for c in real_name):
        raise ValueError('Enter a name of 1–80 characters.')
    try:
        pwd.getpwnam(username)
    except KeyError:
        pass
    else:
        raise ValueError('That account already exists. Choose a new username.')
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)
    if not protected_administrator(bus):
        raise ValueError('Create a separate administrator with a password in Device settings → Users first.')
    path = call(bus, ROOT, SERVICE, 'CreateUser', GLib.Variant('(ssi)', (username, real_name.strip(), 0)))[0]
    try:
        facts = properties(bus, path)
        if facts.get('AccountType') != 0 or not protected_administrator(bus):
            raise RuntimeError('The administrator or standard-account state changed. Passwordless setup stopped.')
        call(bus, path, USER, 'SetPasswordMode', GLib.Variant('(i)', (2,)))
        facts = properties(bus, path)
        if facts.get('AccountType') != 0 or facts.get('PasswordMode') != 2 or facts.get('Locked'):
            raise RuntimeError('AccountsService did not enable the requested sign-in mode.')
    except Exception as error:
        # Retain the newly created standard account for inspection; never delete
        # a home directory as an automatic recovery action.
        raise RuntimeError(f'The standard account {username} was created, but setup did not finish. Open Device settings → Users to review it. {error}') from error
    return f'{real_name.strip()} is ready. Sign out and choose {username}. Administrator changes still need the separate administrator’s password.'


def password_hash(password):
    if not 4 <= len(password) <= 256 or '\0' in password:
        raise ValueError('Use 4–256 characters. Spaces and passphrases are welcome.')
    library = ctypes.CDLL('libcrypt.so.1')
    library.crypt_gensalt_rn.argtypes = [ctypes.c_char_p, ctypes.c_ulong, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
    library.crypt_gensalt_rn.restype = ctypes.c_void_p
    library.crypt.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
    library.crypt.restype = ctypes.c_char_p
    salt = ctypes.create_string_buffer(256)
    random = os.urandom(32)
    if not library.crypt_gensalt_rn(b'$y$', 0, random, len(random), salt, len(salt)):
        raise RuntimeError('The system password hashing service is unavailable.')
    result = library.crypt(password.encode('utf-8'), salt.value)
    if not result or not result.startswith(b'$y$'):
        raise RuntimeError('The system could not hash the password.')
    return result.decode('ascii')


def change_password(password):
    hashed = password_hash(password)
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)
    path = call(bus, ROOT, SERVICE, 'FindUserById', GLib.Variant('(x)', (os.getuid(),)))[0]
    call(bus, path, USER, 'SetPassword', GLib.Variant('(ss)', (hashed, '')))
    return 'Password changed. Your login keyring may still ask for its previous password; no saved secrets were deleted.'


class AccountDialog(Gtk.Window):
    def __init__(self, parent, mode):
        self.mode = mode
        self.busy = False
        super().__init__(title='Password-free standard account' if mode == 'standard' else 'Change my password',
                         transient_for=parent, modal=True, default_width=480, resizable=False,
                         application=parent.get_application())
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        for side in ('top', 'bottom', 'start', 'end'):
            getattr(content, 'set_margin_' + side)(24)
        self.set_child(content)
        description = ('Create a separate everyday account with no password. Anyone using this device can open it. '
                       'Installs and administrator changes need your separate administrator account.' if mode == 'standard' else
                       'Choose at least four characters. You will authenticate through the system dialog to confirm the change.')
        content.append(Gtk.Label(label=description, wrap=True, xalign=0))
        self.first = Gtk.Entry(placeholder_text='Username') if mode == 'standard' else Gtk.PasswordEntry(placeholder_text='New password', show_peek_icon=True)
        self.second = Gtk.Entry(placeholder_text='Display name') if mode == 'standard' else Gtk.PasswordEntry(placeholder_text='Repeat new password', show_peek_icon=True)
        content.append(self.first); content.append(self.second)
        self.status = Gtk.Label(wrap=True, xalign=0, selectable=True)
        content.append(self.status)
        self.submit = Gtk.Button(label='Create standard account' if mode == 'standard' else 'Change password')
        self.submit.add_css_class('suggested-action')
        self.submit.connect('clicked', self.start)
        content.append(self.submit)
        self.connect('close-request', self.close_requested)

    def close_requested(self, *_):
        if self.busy:
            return True
        self.first.set_text(''); self.second.set_text('')
        return False

    def start(self, *_):
        if self.busy:
            return
        first, second = self.first.get_text(), self.second.get_text()
        if self.mode == 'password' and (first != second or not 4 <= len(first) <= 256):
            self.status.set_text('Enter matching passwords of 4–256 characters.'); return
        self.busy = True
        self.submit.set_sensitive(False); self.first.set_sensitive(False); self.second.set_sensitive(False)
        self.status.set_text('Confirm the system authentication prompt…')
        if self.mode == 'password':
            self.first.set_text(''); self.second.set_text('')
        def worker():
            try:
                result = create_standard(first, second) if self.mode == 'standard' else change_password(first)
                GLib.idle_add(self.finish, result, True)
            except Exception as error:
                GLib.idle_add(self.finish, str(error), False)
        threading.Thread(target=worker, daemon=True).start()

    def finish(self, message, success):
        self.busy = False
        self.status.set_text(message)
        if success:
            self.submit.set_label('Done')
            self.submit.disconnect_by_func(self.start)
            self.submit.connect('clicked', lambda *_: self.close())
        else:
            self.first.set_sensitive(True); self.second.set_sensitive(True)
        self.submit.set_sensitive(True)
        return False
