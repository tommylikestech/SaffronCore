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
from gi.repository import Adw, Gio, GLib, Gtk
from online import check, download, feed_url, newer, https_url

HELPER='/usr/libexec/saffroncore-offline-update'
ONLINE='/usr/libexec/saffroncore-online-install'


def run(arguments, privileged=False):
    result=subprocess.run((['pkexec'] if privileged else [])+arguments,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if result.returncode==126:raise RuntimeError('Authentication was cancelled. Nothing further was scheduled.')
    if result.returncode:raise RuntimeError(result.stdout.strip() or 'The operation could not finish. View the update log.')
    return result.stdout.strip()


def installed(name):
    return run(['dpkg-query','-W','-f=${Version}',name])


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


class Update(Adw.Application):
    def __init__(self):
        super().__init__(application_id='org.saffroncore.SystemUpdate',flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.connect('activate',self.activate)
        self.busy=False;self.candidate=None;self.package_count=0;self.controls=[]
        self.settings_file=Path(GLib.get_user_config_dir())/'saffroncore-updates/settings.json'

    def activate(self,*_):
        try:state=json.loads(run([HELPER,'status']))
        except Exception as error:state={'phase':'unknown','message':str(error)}
        if '--result' in sys.argv:
            seen=Path(GLib.get_user_state_dir())/'saffroncore/update-result'
            if state['phase'] not in ('complete','failed') or (seen.exists() and seen.read_text()==state.get('attempt','')):
                self.quit();return
            seen.parent.mkdir(parents=True,exist_ok=True);seen.write_text(state.get('attempt',''))
        try:saved=json.loads(self.settings_file.read_text());assert isinstance(saved,dict)
        except (OSError,ValueError,AssertionError):saved={}
        self.window=Adw.ApplicationWindow(application=self,title='SaffronCore Updates',default_width=720,default_height=650)
        self.window.connect('close-request',lambda *_:self.busy)
        outer=Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        header=Adw.HeaderBar();outer.append(header)
        self.stack=Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE,vexpand=True)
        header.set_title_widget(Gtk.StackSwitcher(stack=self.stack))
        self.system=self.page('system','System updates','SaffronCore','Desktop and system features. Your files and account stay in place.')
        try:version=installed('saffroncore-desktop')
        except Exception:version='Unknown'
        self.label(self.system,'Installed version '+version,style='dim-label')
        self.system_message=self.label(self.system,state['message'] if state['phase'] in ('prepared','failed') or '--result' in sys.argv else 'Check for a newer release before installing.')
        actions=Gtk.Box(spacing=10);self.system.append(actions)
        self.check_button=self.button(actions,'Check for updates',self.check_system,True)
        self.install_button=self.button(actions,'Install update',self.install_system,True);self.install_button.set_visible(False)
        self.cancel_button=self.button(actions,'Cancel scheduled update',self.cancel_update);self.cancel_button.set_visible(False)
        expander=Gtk.Expander(label='Update channel and source',expanded='--online' in sys.argv)
        settings=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10);settings.set_margin_top(12)
        self.channel=Gtk.DropDown.new_from_strings(['Testing','Stable']);self.channel.set_selected(0 if saved.get('channel')=='testing' else 1)
        settings.append(self.channel);self.controls.append(self.channel)
        self.label(settings,'Testing is opt-in; it never becomes Stable automatically.',style='dim-label')
        self.url=Gtk.Entry(text=str(saved.get('url',feed_url())),placeholder_text='HTTPS releases.txt URL');settings.append(self.url);self.controls.append(self.url)
        self.label(settings,'Optional private-mirror token. Leave empty for SaffronCore.',style='dim-label')
        self.token=Gtk.PasswordEntry(show_peek_icon=True);settings.append(self.token);self.controls.append(self.token)
        self.channel.connect('notify::selected',lambda *_:self.invalidate())
        self.url.connect('changed',lambda *_:self.invalidate());self.token.connect('notify::text',lambda *_:self.invalidate())
        expander.set_child(settings);self.system.append(expander)
        self.label(self.system,'USB/local updates are recommended. The installed USB package is checked here too; no USB boot is needed.',style='dim-label')
        self.packages=self.page('packages','Package updates','Apps & libraries','Updates from your configured Debian repositories. These do not install a SaffronCore release.')
        self.package_message=self.label(self.packages,'Check for available package updates.')
        package_actions=Gtk.Box(spacing=10);self.packages.append(package_actions)
        self.button(package_actions,'Check package updates',self.check_packages,True)
        self.package_install=self.button(package_actions,'Install package updates',self.install_packages,True);self.package_install.set_visible(False)
        self.package_list=self.label(self.packages,'',style='monospace')
        self.label(self.packages,'Package holds are respected. Packages are not removed, and this page never restarts automatically.',style='dim-label')
        outer.append(self.stack)
        bottom=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12)
        for side in ('start','end','bottom'):getattr(bottom,'set_margin_'+side)(24)
        recovery=Gtk.Expander(label='Logs and recovery')
        tools=Gtk.Box(spacing=8);tools.set_margin_top(10)
        self.button(tools,'Update log',lambda:self.report('log'))
        self.button(tools,'Hardware report',lambda:self.report('hardware'))
        self.button(tools,'Firmware settings',self.firmware)
        recovery.set_child(tools);bottom.append(recovery)
        self.label(bottom,'Back up important files. USB is available if an OTA update fails. Updates do not provide a full disk rollback.',style='caption')
        outer.append(bottom);self.window.set_content(outer)
        if '--packages' in sys.argv:self.stack.set_visible_child_name('packages')
        self.window.present()

    def page(self,name,title,heading,subtitle):
        page=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=18)
        for side in ('top','bottom','start','end'):getattr(page,'set_margin_'+side)(28)
        self.label(page,heading,style='title-1');self.label(page,subtitle,style='dim-label')
        scroll=Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER);scroll.set_child(page)
        self.stack.add_titled(scroll,name,title)
        return page

    def label(self,parent,text,style=None):
        label=Gtk.Label(label=text,wrap=True,xalign=0,selectable=True)
        if style:label.add_css_class(style)
        parent.append(label);return label

    def button(self,parent,title,action,primary=False):
        button=Gtk.Button(label=title)
        if primary:button.add_css_class('suggested-action')
        button.connect('clicked',lambda *_:action());parent.append(button);self.controls.append(button)
        return button

    def invalidate(self):
        self.candidate=None;self.install_button.set_visible(False);self.cancel_button.set_visible(False)
        self.system_message.set_text('Source changed. Check for updates again.')

    def work(self,message,label,task,completed):
        if self.busy:return
        self.busy=True;label.set_text(message)
        for control in self.controls:control.set_sensitive(False)
        def thread():
            try:result=task();error=None
            except Exception as exception:result=None;error=str(exception)
            GLib.idle_add(finish,result,error)
        def finish(result,error):
            self.busy=False
            for control in self.controls:control.set_sensitive(True)
            if error:label.set_text(error)
            else:
                try:completed(result)
                except Exception as exception:label.set_text(str(exception))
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
                self.settings_file.parent.mkdir(parents=True,exist_ok=True)
                fd,name=tempfile.mkstemp(prefix='.settings-',dir=self.settings_file.parent)
                try:
                    with os.fdopen(fd,'w') as stream:json.dump({'channel':channel,'url':url},stream)
                    os.replace(name,self.settings_file)
                finally:
                    if os.path.exists(name):os.unlink(name)
            return result
        self.work('Checking the signed release list and local package…',self.system_message,task,self.system_ready)

    def system_ready(self,result):
        self.candidate=result['candidate'];self.system_message.set_text(result['message'])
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
                  lambda text:self.system_ready({'candidate':None,'message':text+' Check again to prepare it later.'}))

    def check_packages(self):
        self.package_count=0;self.package_install.set_visible(False);self.package_list.set_text('')
        def finished(result):
            packages=json.loads(result)['packages'];self.package_count=len(packages)
            self.package_message.set_text(f'{len(packages)} package updates available.' if packages else 'Your Debian packages are up to date.')
            self.package_install.set_visible(bool(packages))
            self.package_list.set_text('\n'.join(f'{p["name"]}  {p["installed"]} → {p["available"]}' for p in packages[:25])+('\n…' if len(packages)>25 else ''))
        self.work('Refreshing Debian package lists… Administrator authentication is required.',self.package_message,
                  lambda:run([ONLINE,'--check-packages'],True),finished)

    def install_packages(self):
        if not self.package_count:return
        def finished(text):
            self.package_count=0;self.package_install.set_visible(False);self.package_list.set_text('')
            self.package_message.set_text(text+ ('\nSome packages request a restart. Save work and restart when convenient.' if Path('/var/run/reboot-required').exists() else ''))
        self.work('Installing Debian package updates… Keep power connected.',self.package_message,lambda:run([ONLINE,'--packages-only'],True),finished)

    def report(self,action):
        def display(text):
            window=Adw.Window(title='Update log' if action=='log' else 'Hardware report',transient_for=self.window,default_width=700,default_height=480)
            box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL);box.append(Adw.HeaderBar())
            view=Gtk.TextView(editable=False,monospace=True,wrap_mode=Gtk.WrapMode.WORD_CHAR);view.get_buffer().set_text(text)
            scroll=Gtk.ScrolledWindow(vexpand=True);scroll.set_child(view);box.append(scroll);window.set_content(box);window.present()
        self.work('Opening report…',self.system_message,lambda:run([HELPER,action],action=='log'),display)

    def firmware(self):
        dialog=Adw.AlertDialog(heading='Restart into firmware settings?',body='Save your work first. This restarts the computer into UEFI setup; it does not flash firmware.')
        dialog.add_response('cancel','Cancel');dialog.add_response('restart','Restart');dialog.set_default_response('cancel');dialog.set_close_response('cancel')
        dialog.connect('response',lambda _,response:self.work('Restarting…',self.system_message,lambda:run([HELPER,'firmware'],True),lambda _:None) if response=='restart' else None)
        dialog.present(self.window)
