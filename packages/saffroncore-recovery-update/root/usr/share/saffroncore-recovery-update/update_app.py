"""Separate checked SaffronCore releases from Debian package maintenance."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import gi
gi.require_version('Gtk','4.0')
gi.require_version('Adw','1')
from gi.repository import Adw, Gio, GLib, Gtk, Pango
from saffron_ui import apply as apply_interface
from online import check, download, feed_url, newer, https_url

HELPER='/usr/libexec/saffroncore-offline-update'
ONLINE='/usr/libexec/saffroncore-online-install'


def run(arguments, privileged=False, timeout=None):
    result=subprocess.run((['pkexec'] if privileged else [])+arguments,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
    if result.returncode==126:raise RuntimeError('Authentication was cancelled. Nothing further was scheduled.')
    if result.returncode:raise RuntimeError(result.stdout.strip() or 'The operation could not finish. View the update log.')
    return result.stdout.strip()


def installed(name, timeout=None):
    return run(['dpkg-query','-W','-f=${Version}',name],timeout=timeout)


def system_check(channel,token,url):
    info=json.loads(run([HELPER,'inspect']));desktop=installed('saffroncore-desktop')
    local_new=newer(info['version'],desktop)
    candidate={'kind':'local','version':info['version']} if local_new else None
    if info['status']['phase']=='prepared' and local_new:
        return {'candidate':{'kind':'prepared','version':info['version']},'message':'The checked update is ready. Save your work before restarting.'}
    error=None
    try:
        meta,_=check(channel,token,url)
        if meta and newer(meta['version'],installed('saffroncore-recovery-update')):
            candidate={'kind':'online','version':meta['version'],'meta':meta,'url':url,'channel':channel}
    except Exception as exception:error=str(exception)
    if candidate:
        message='SaffronCore '+candidate['version']+' is available.'
        if error:message+=' The USB/local package is available; the online check failed: '+error
    else:message='Could not check online releases: '+error if error else 'SaffronCore is up to date. No installation or restart is needed.'
    return {'candidate':candidate,'message':message}


class UpdatePages:
    """Reusable update pages hosted by Home; the standalone shell supports old clients."""
    def __init__(self, window):
        self.window=window
        self.busy=False;self.candidate=None;self.package_count=0;self.controls=[]
        self._status_generation=0;self._startup_pending=True
        self.settings_file=Path(GLib.get_user_config_dir())/'saffroncore-updates/settings.json'
        try:saved=json.loads(self.settings_file.read_text());assert isinstance(saved,dict)
        except (OSError,ValueError,AssertionError):saved={}
        self.system=self.page('SaffronCore updates','A fresh chapter for your desktop.','saffroncore-release-update')
        self.installed_label=self.label(self.system,'Reading installed version…',style='update-version')
        self.system_message=self.status_card(self.system,'Check when you’re ready',
            'Find the latest SaffronCore features and fixes. Your files and settings stay with you.')
        self.system_status_title=self._status_title;self.system_status_icon=self._status_icon
        self.system_progress=self.progress(self.system)
        actions=Gtk.Box(spacing=10);self.system.append(actions)
        self.check_button=self.button(actions,'Check for updates',self.check_system,True)
        self.install_button=self.button(actions,'Install update',self.install_system,True);self.install_button.set_visible(False)
        self.cancel_button=self.button(self.system,'Cancel scheduled update',self.cancel_update);self.cancel_button.set_visible(False)
        self.cancel_button.set_halign(Gtk.Align.START)
        self.label(self.system,'Nothing installs or restarts until you choose. A prepared update installs on your next restart.',style='dim-label')
        notices=Gtk.Box(spacing=12)
        caption=self.label(notices,'Check for updates when I sign in',style='heading');caption.set_hexpand(True)
        self.login_check=Gtk.Switch(active=saved.get('check_on_login',True),valign=Gtk.Align.CENTER)
        self.controls.append(self.login_check)
        self.login_check.set_tooltip_text('Notify only. Nothing installs or restarts automatically.')
        self.login_check.connect('notify::active',lambda *_:self.save_login_check())
        notices.append(self.login_check);self.system.append(notices)
        self.label(self.system,'Login checks notify you about new SaffronCore releases and packages in the latest downloaded lists. Review or dismiss the notification; you stay in control.',style='caption')
        recovery=Gtk.Expander(label='USB update & recovery')
        tools=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10);tools.set_margin_top(12)
        self.label(tools,'USB/local updates are recommended if OTA is unavailable. Install the complete USB package, then check here. No USB boot is needed.')
        for title,action in [('View update log',lambda:self.report('log')),('Hardware report',lambda:self.report('hardware')),('Restart into firmware settings',self.firmware)]:
            self.button(tools,title,action).set_halign(Gtk.Align.START)
        recovery.set_child(tools);self.system.append(recovery)
        expander=Gtk.Expander(label='Channel & update source')
        settings=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10);settings.set_margin_top(12)
        self.channel=Gtk.DropDown.new_from_strings(['Testing','Stable']);self.channel.set_selected(0 if saved.get('channel')=='testing' else 1)
        settings.append(self.channel);self.controls.append(self.channel)
        self.label(settings,'Stable is recommended. Testing is opt-in and stays separate.',style='dim-label')
        self.url=Gtk.Entry(text=str(saved.get('url',feed_url())),placeholder_text='HTTPS releases.txt URL');settings.append(self.url);self.controls.append(self.url)
        self.label(settings,'Private mirror token — leave empty for SaffronCore.',style='dim-label')
        self.token=Gtk.PasswordEntry(show_peek_icon=True);settings.append(self.token);self.controls.append(self.token)
        self.channel.connect('notify::selected',lambda *_:self.invalidate())
        self.url.connect('changed',lambda *_:self.invalidate());self.token.connect('notify::text',lambda *_:self.invalidate())
        expander.set_child(settings);self.system.append(expander)
        self.label(self.system,'Back up important files before updating. Updates do not provide a full disk rollback.',style='caption')
        self.packages=self.page('Apps & system packages','Keep the essentials in good shape.','saffroncore-package-updates')
        self.package_message=self.status_card(self.packages,'Ready for a check','Security fixes, drivers, apps and libraries for your SaffronCore device.')
        self.package_status_title=self._status_title;self.package_status_icon=self._status_icon
        self.package_progress=self.progress(self.packages)
        package_actions=Gtk.Box(spacing=10);self.packages.append(package_actions)
        self.package_check=self.button(package_actions,'Check for updates',self.check_packages,True)
        self.package_install=self.button(package_actions,'Install updates',self.install_packages,True);self.package_install.set_visible(False)
        self.package_details=Gtk.Expander(label='Available packages');self.package_details.set_visible(False)
        self.package_rows=Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE);self.package_rows.add_css_class('boxed-list')
        details=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12);details.append(self.package_rows)
        self.package_more=self.button(details,'Show more packages',self.show_more_packages);self.package_more.set_visible(False)
        self._package_items=[];self._package_shown=0
        self.package_details.set_child(details);self.packages.append(self.package_details)
        self.label(self.packages,'SaffronCore is based on Debian. These packages keep that foundation, your drivers and your apps up to date. SaffronCore releases have their own page. Update Flatpak apps with flatpak update or your preferred app manager.',style='dim-label')
        self.label(self.packages,'Package holds and your configuration are respected. No packages are removed and no restart is automatic.',style='caption')
        self.load_local_status()

    def load_local_status(self):
        """Read local metadata without blocking navigation or checking a feed."""
        generation=self._status_generation
        def collect():
            try:version=installed('saffroncore-desktop',timeout=5)
            except Exception:version='Unknown'
            try:
                state=json.loads(run([HELPER,'status'],timeout=5))
                if not isinstance(state,dict):state={}
            except Exception:state={}
            GLib.idle_add(finish,version,state)
        def finish(version,state):
            self._startup_pending=False
            self.installed_label.set_text('SaffronCore '+version+' is installed')
            # A check, source edit or other action owns its newer status text.
            if generation==self._status_generation and state.get('phase') in ('prepared','failed','complete'):
                self.system_message.set_text(str(state.get('message','')))
            return False
        threading.Thread(target=collect,daemon=True).start()

    def save_login_check(self):
        try:
            try:saved=json.loads(self.settings_file.read_text());assert isinstance(saved,dict)
            except (OSError,ValueError,AssertionError):saved={}
            saved['check_on_login']=self.login_check.get_active()
            self.save_preferences(saved)
        except OSError as error:
            self.system_message.set_text('Could not save update notification preference: '+str(error))

    def save_preferences(self,saved):
        self.settings_file.parent.mkdir(parents=True,exist_ok=True)
        fd,name=tempfile.mkstemp(prefix='.settings-',dir=self.settings_file.parent)
        try:
            with os.fdopen(fd,'w') as stream:json.dump(saved,stream)
            os.replace(name,self.settings_file)
        finally:
            if os.path.exists(name):os.unlink(name)

    def page(self,heading,subtitle,icon):
        page=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=20)
        page.add_css_class('update-page')
        hero=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12);hero.add_css_class('update-hero')
        artwork=Path(__file__).with_name('artwork')/(icon+'.svg')
        image=Gtk.Image.new_from_gicon(Gio.FileIcon.new(Gio.File.new_for_path(str(artwork)))) if artwork.is_file() else Gtk.Image.new_from_icon_name(icon)
        image.set_pixel_size(88);hero.append(image)
        title=self.label(hero,heading,style='update-title');title.set_xalign(.5);title.set_justify(Gtk.Justification.CENTER)
        text=self.label(hero,subtitle,style='dim-label');text.set_xalign(.5);text.set_justify(Gtk.Justification.CENTER)
        page.append(hero)
        return page

    def status_card(self,page,title,message):
        card=Gtk.Box(spacing=14);card.add_css_class('update-status')
        self._status_icon=Gtk.Image.new_from_icon_name('view-refresh-symbolic');self._status_icon.set_pixel_size(26)
        self._status_icon.set_valign(Gtk.Align.START);card.append(self._status_icon)
        words=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8);words.set_hexpand(True);card.append(words)
        self._status_title=self.label(words,title,style='heading')
        detail=self.label(words,message,style='dim-label');page.append(card)
        return detail

    def progress(self,page):
        row=Gtk.Box(spacing=10);row.set_visible(False)
        spinner=Gtk.Spinner();row.append(spinner)
        self.label(row,'Working… Keep this window open.',style='dim-label');page.append(row)
        row.spinner=spinner
        return row

    def status(self,packages,title,icon):
        (self.package_status_title if packages else self.system_status_title).set_text(title)
        (self.package_status_icon if packages else self.system_status_icon).set_from_icon_name(icon)

    def label(self,parent,text,style=None):
        label=Gtk.Label(label=text,wrap=True,xalign=0,selectable=True)
        label.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        if style:label.add_css_class(style)
        parent.append(label);return label

    def button(self,parent,title,action,primary=False):
        button=Gtk.Button(label=title)
        if primary:button.add_css_class('suggested-action')
        button.connect('clicked',lambda *_:action());parent.append(button);self.controls.append(button)
        return button

    def invalidate(self):
        self._status_generation+=1
        self.candidate=None;self.install_button.set_visible(False);self.cancel_button.set_visible(False)
        self.system_message.set_text('Source changed. Check for updates again.')
        self.status(False,'Ready for a new check','view-refresh-symbolic')

    def work(self,message,label,task,completed):
        if self.busy:return
        self._status_generation+=1
        self.busy=True;label.set_text(message)
        packages=label is self.package_message
        progress=self.package_progress if packages else self.system_progress
        progress.set_visible(True);progress.spinner.start()
        self.status(packages,'Working on it…','view-refresh-symbolic')
        for control in self.controls:control.set_sensitive(False)
        def thread():
            try:result=task();error=None
            except Exception as exception:result=None;error=str(exception)
            GLib.idle_add(finish,result,error)
        def finish(result,error):
            self.busy=False
            progress.spinner.stop();progress.set_visible(False)
            for control in self.controls:control.set_sensitive(True)
            if error:
                label.set_text(error);self.status(packages,'Could not finish','dialog-warning-symbolic')
            else:
                try:completed(result)
                except Exception as exception:
                    label.set_text(str(exception));self.status(packages,'Could not finish','dialog-warning-symbolic')
            return False
        threading.Thread(target=thread,daemon=True).start()

    def check_system(self):
        self.candidate=None;self.install_button.set_visible(False);self.cancel_button.set_visible(False)
        channel=['testing','stable'][self.channel.get_selected()];url=self.url.get_text().strip();token=self.token.get_text().strip()
        def task():
            https_url(url)
            result=system_check(channel,token,url)
            # Remember the channel and a plain mirror URL, never credentials.
            from urllib.parse import urlsplit
            if not urlsplit(url).query and not urlsplit(url).fragment:
                try:saved=json.loads(self.settings_file.read_text());assert isinstance(saved,dict)
                except (OSError,ValueError,AssertionError):saved={}
                saved.update(channel=channel,url=url)
                self.save_preferences(saved)
            return result
        self.work('Checking the signed release list and local package…',self.system_message,task,self.system_ready)

    def system_ready(self,result):
        self.candidate=result['candidate'];self.system_message.set_text(result['message'])
        if self.candidate:
            ready=self.candidate['kind']=='prepared'
            self.status(False,'Ready when you are' if ready else 'Something new is here','emblem-ok-symbolic' if ready else 'software-update-available-symbolic')
        elif result.get('cancelled'):
            self.status(False,'Update cancelled','process-stop-symbolic')
        else:
            failed=result['message'].startswith('Could not')
            self.status(False,'Could not check' if failed else 'You’re up to date','dialog-warning-symbolic' if failed else 'emblem-ok-symbolic')
        self.install_button.set_visible(self.candidate is not None)
        self.cancel_button.set_visible(bool(self.candidate and self.candidate['kind']=='prepared'))
        if self.candidate:
            action={'prepared':'Restart & install','online':'Download & prepare','local':'Prepare update'}[self.candidate['kind']]
            self.install_button.set_label(action+' '+self.candidate['version'])

    def install_system(self):
        candidate=self.candidate
        if not candidate:return
        token=self.token.get_text().strip()
        def task():
            if candidate['kind']=='prepared':return run([HELPER,'prepare-reboot'],True)
            if candidate['kind']=='local':run([HELPER,'prepare'],True)
            else:
                with tempfile.TemporaryDirectory(prefix='saffroncore-download-') as directory:
                    meta=download(candidate['channel'],token,Path(directory),candidate['url'])
                    if any(meta[key]!=candidate['meta'][key] for key in ('version','sha256','sequence')):
                        raise RuntimeError('The available release changed. Check for updates again before installing.')
                    run([ONLINE,'--system-only',directory],True)
            info=json.loads(run([HELPER,'inspect']))
            if info['status']['phase']!='prepared':raise RuntimeError('The update was not staged. Check the update log.')
            return {'candidate':{'kind':'prepared','version':info['version']},'message':'Ready to install. Save your work and choose Restart & install when ready.'}
        self.work('Preparing the checked update… Administrator authentication may be required.',self.system_message,task,
                  lambda result:self.system_ready(result) if isinstance(result,dict) else self.system_message.set_text(result))

    def cancel_update(self):
        self.work('Cancelling the scheduled update…',self.system_message,lambda:run([HELPER,'cancel'],True),
                  lambda text:self.system_ready({'candidate':None,'message':text+' Check again to prepare it later.','cancelled':True}))

    def check_packages(self):
        self.package_count=0;self.package_install.set_visible(False);self.package_details.set_visible(False)
        self._package_items=[];self._package_shown=0;self.package_more.set_visible(False)
        while child:=self.package_rows.get_first_child():self.package_rows.remove(child)
        def finished(result):
            packages=json.loads(result)['packages'];self.package_count=len(packages)
            self.status(True,'Updates are ready' if packages else 'Everything’s current','software-update-available-symbolic' if packages else 'emblem-ok-symbolic')
            self.package_message.set_text(f'{len(packages)} packages can be updated. Review the list, then install when you’re ready.' if packages else 'No package upgrades are available from your configured repositories.')
            self.package_install.set_visible(bool(packages));self.package_details.set_visible(bool(packages))
            self.package_install.set_label(f'Install {len(packages)} updates')
            self.package_details.set_label(f'Available packages ({len(packages)})')
            self._package_items=packages;self.show_more_packages()
        self.work('Checking configured Debian repositories… Administrator authentication is required.',self.package_message,
                  lambda:run([ONLINE,'--check-packages'],True),finished)

    def show_more_packages(self):
        end=min(self._package_shown+50,len(self._package_items))
        for item in self._package_items[self._package_shown:end]:
            row=Adw.ActionRow(title=item['name'],subtitle=item['installed']+' → '+item['available']);row.set_use_markup(False)
            row.add_prefix(Gtk.Image.new_from_icon_name('package-x-generic-symbolic'));self.package_rows.append(row)
        self._package_shown=end
        remaining=len(self._package_items)-end
        self.package_more.set_visible(remaining>0)
        self.package_more.set_label(f'Show {min(50,remaining)} more packages · {end} shown')

    def install_packages(self):
        if not self.package_count:return
        def finished(text):
            self.package_count=0;self.package_install.set_visible(False);self.package_details.set_visible(False)
            self.status(True,'Updates installed','emblem-ok-symbolic')
            self.package_message.set_text(text+ ('\nSome packages request a restart. Save work and restart when convenient.' if Path('/var/run/reboot-required').exists() else ''))
        self.work('Installing Debian package updates… Keep power connected.',self.package_message,lambda:run([ONLINE,'--packages-only'],True),finished)

    def report(self,action):
        def display(text):
            window=Adw.Window(title='Update log' if action=='log' else 'Hardware report',transient_for=self.window,default_width=700,default_height=480)
            box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL);box.append(Adw.HeaderBar())
            view=Gtk.TextView(editable=False,monospace=True,wrap_mode=Gtk.WrapMode.WORD_CHAR);view.get_buffer().set_text(text)
            scroll=Gtk.ScrolledWindow(vexpand=True);scroll.set_child(view);box.append(scroll);window.set_content(box);window.present()
            self.status(False,'Report opened','text-x-generic-symbolic')
            self.system_message.set_text('Your report is open in a separate window. Check for updates when you’re ready.')
        self.work('Opening report…',self.system_message,lambda:run([HELPER,action],action=='log'),display)

    def firmware(self):
        dialog=Adw.AlertDialog(heading='Restart into firmware settings?',body='Save your work first. This restarts the computer into UEFI setup; it does not flash firmware.')
        dialog.add_response('cancel','Cancel');dialog.add_response('restart','Restart');dialog.set_default_response('cancel');dialog.set_close_response('cancel')
        dialog.connect('response',lambda _,response:self.work('Restarting…',self.system_message,lambda:run([HELPER,'firmware'],True),lambda _:None) if response=='restart' else None)
        dialog.present(self.window)


def result_should_open():
    """Show each completed/failed update once; shared by old and integrated entry points."""
    if '--result' not in sys.argv:return True
    try:state=json.loads(run([HELPER,'status']))
    except Exception:return False
    seen=Path(GLib.get_user_state_dir())/'saffroncore/update-result'
    if state['phase'] not in ('complete','failed') or (seen.exists() and seen.read_text()==state.get('attempt','')):return False
    seen.parent.mkdir(parents=True,exist_ok=True);seen.write_text(state.get('attempt',''))
    return True


class Update(Adw.Application):
    """Fallback for installing the USB updater on a pre-2.0 desktop."""
    def __init__(self):
        super().__init__(application_id='org.saffroncore.SystemUpdate',flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.connect('activate',self.activate)
    def activate(self,*_):
        self.window=Adw.ApplicationWindow(application=self,title='SaffronCore Updates',default_width=760,default_height=720)
        apply_interface(self.window)
        self.pages=UpdatePages(self.window)
        self.window.connect('close-request',lambda *_:self.pages.busy)
        outer=Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        header=Adw.HeaderBar();outer.append(header)
        stack=Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE,vexpand=True)
        header.set_title_widget(Gtk.StackSwitcher(stack=stack))
        for name,title,page in [('updates','SaffronCore',self.pages.system),('packages','Apps & system',self.pages.packages)]:
            for side in ('start','end','top','bottom'):getattr(page,'set_margin_'+side)(24)
            scroll=Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER);scroll.set_child(page);stack.add_titled(scroll,name,title)
        outer.append(stack);self.window.set_content(outer)
        if '--packages' in sys.argv:stack.set_visible_child_name('packages')
        self.window.present()
