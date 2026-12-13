"""Home account management through AccountsService's existing polkit boundary.

Original SaffronCore code, GPL-3.0-or-later, 2026. Never removes home directories.
"""
import os
import threading
from gi.repository import Adw, Gio, GLib, Gtk
from accounts import AccountDialog, call, properties, SERVICE, ROOT, USER


def users(bus):
    result = []
    for path in call(bus, ROOT, SERVICE, 'ListCachedUsers')[0]:
        facts = properties(bus, path)
        if not facts.get('SystemAccount', True) and facts.get('Uid', 0) >= 1000:
            result.append((path, facts))
    return sorted(result, key=lambda item: item[1].get('UserName', '').casefold())


def edit_user(path, action, argument):
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
    entries = users(bus)
    facts = next((facts for candidate, facts in entries if candidate == path), None)
    if facts is None or facts.get('LocalAccount') is not True:
        raise ValueError('This local account is no longer available. Refresh the account list.')
    uid = facts['Uid']
    if action in ('type', 'lock', 'remove'):
        if uid == os.getuid():
            raise ValueError('Use another administrator account to change your own access.')
        remaining = any(candidate != path and item.get('AccountType') == 1 and
                        not item.get('Locked', True) and item.get('PasswordMode') == 0
                        for candidate, item in entries)
        if not remaining:
            raise ValueError('Keep another unlocked administrator with a password before changing this account.')
    if action == 'name':
        if not argument.strip() or len(argument) > 80 or any(ord(char) < 32 for char in argument):
            raise ValueError('Enter a display name of 1–80 characters.')
        call(bus, path, USER, 'SetRealName', GLib.Variant('(s)', (argument.strip(),)))
    elif action == 'type':
        if argument not in (0, 1): raise ValueError('Unknown account type')
        call(bus, path, USER, 'SetAccountType', GLib.Variant('(i)', (argument,)))
    elif action == 'lock':
        call(bus, path, USER, 'SetLocked', GLib.Variant('(b)', (bool(argument),)))
    elif action == 'remove':
        call(bus, ROOT, SERVICE, 'DeleteUser', GLib.Variant('(xb)', (uid, False)))
    else:
        raise ValueError('Unknown account action')


class UsersDialog(Adw.Dialog):
    def __init__(self):
        super().__init__(title='Users & passwords', content_width=600, content_height=650)
        self.add_css_class('native-device-settings')
        self.closed = self.busy = False
        self.entries = []
        self.connect('closed', lambda *_: self.cleanup())
        toolbar = Adw.ToolbarView(); self.set_child(toolbar)
        header = Adw.HeaderBar(); toolbar.add_top_bar(header)
        self.refresh_button = Gtk.Button(icon_name='view-refresh-symbolic', tooltip_text='Refresh accounts')
        self.refresh_button.connect('clicked', lambda *_: self.refresh()); header.pack_end(self.refresh_button)
        self.banner = Adw.Banner(revealed=False); toolbar.add_top_bar(self.banner)
        self.page = Adw.PreferencesPage(); toolbar.set_content(self.page)
        actions = Adw.PreferencesGroup(); self.page.add(actions)
        for title, mode in [('Change my password', 'password'), ('Add standard account', 'standard')]:
            row = Adw.ActionRow(title=title, activatable=True, use_markup=False)
            row.add_suffix(Gtk.Image(icon_name='go-next-symbolic'))
            row.connect('activated', lambda _, value=mode: AccountDialog(self.get_root(), value).present())
            actions.add(row)
        self.group = Adw.PreferencesGroup(title='Accounts on this device',
            description='Administrator approval is required for account changes. Removing an account keeps its home directory and files.')
        self.page.add(self.group)
        self.rows = []
        self.refresh()

    def cleanup(self):
        self.closed = True

    def work(self, function):
        if self.busy or self.closed: return
        self.busy = True; self.set_can_close(False); self.page.set_sensitive(False)
        self.refresh_button.set_sensitive(False)
        self.banner.set_title('Waiting for the system…'); self.banner.set_revealed(True)
        def worker():
            try: result, error = function(), None
            except Exception as problem: result, error = None, str(problem)
            GLib.idle_add(self.finished, result, error)
        threading.Thread(target=worker, daemon=True).start()

    def finished(self, result, error):
        self.busy = False
        if self.closed: return False
        self.set_can_close(True); self.page.set_sensitive(True); self.refresh_button.set_sensitive(True)
        self.banner.set_title(error or ''); self.banner.set_revealed(bool(error))
        if result is not None:
            self.entries = result; self.render()
        return False

    def refresh(self):
        self.work(lambda: users(Gio.bus_get_sync(Gio.BusType.SYSTEM, None)))

    def change(self, path, action, argument):
        def worker():
            edit_user(path, action, argument)
            return users(Gio.bus_get_sync(Gio.BusType.SYSTEM, None))
        self.work(worker)

    def confirm(self, path, action, argument, title, detail):
        dialog = Adw.AlertDialog(heading=title, body=detail)
        dialog.add_response('cancel', 'Cancel'); dialog.add_response('apply', 'Confirm')
        dialog.set_close_response('cancel'); dialog.set_default_response('cancel')
        dialog.set_response_appearance('apply', Adw.ResponseAppearance.DESTRUCTIVE if action == 'remove' else Adw.ResponseAppearance.SUGGESTED)
        dialog.connect('response', lambda _, response: self.change(path, action, argument) if response == 'apply' else None)
        dialog.present(self)

    def render(self):
        for row in self.rows: self.group.remove(row)
        self.rows = []
        for path, facts in self.entries:
            username = facts.get('UserName', '')
            title = facts.get('RealName') or username
            role = 'Administrator' if facts.get('AccountType') == 1 else 'Standard account'
            local = facts.get('LocalAccount') is True
            subtitle = username + ' · ' + role + (' · Sign-in disabled' if facts.get('Locked') else '')
            if facts.get('Uid') == os.getuid(): subtitle += ' · You'
            if not local: subtitle += ' · Managed by your organization'
            row = Adw.ExpanderRow(title=title, subtitle=subtitle, use_markup=False)
            row.add_prefix(Gtk.Image(icon_name='avatar-default-symbolic'))
            self.group.add(row); self.rows.append(row)
            if not local: continue
            name = Adw.EntryRow(title='Display name', text=facts.get('RealName', ''), show_apply_button=True)
            name.connect('apply', lambda entry, target=path: self.change(target, 'name', entry.get_text()))
            row.add_row(name)
            if facts['Uid'] == os.getuid(): continue
            actions = [
                ('Make standard account' if facts.get('AccountType') == 1 else 'Make administrator', 'type', 0 if facts.get('AccountType') == 1 else 1,
                 'Change the permissions for ' + username + '?'),
                ('Enable sign-in' if facts.get('Locked') else 'Disable sign-in', 'lock', not facts.get('Locked'),
                 'Change password sign-in access for ' + username + '? Existing sessions are not terminated.'),
                ('Remove account, keep files', 'remove', None,
                 'Remove ' + username + ' from the account list? Their home directory and files will remain on disk.')]
            for title, action, argument, detail in actions:
                control = Adw.ActionRow(title=title, activatable=True, use_markup=False)
                control.add_suffix(Gtk.Image(icon_name='go-next-symbolic'))
                control.connect('activated', lambda _, p=path, a=action, v=argument, t=title, d=detail:self.confirm(p,a,v,t,d))
                row.add_row(control)
