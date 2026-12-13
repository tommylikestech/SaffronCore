#!/usr/bin/python3
"""Exercise real Flatpak default registration offline in isolated QA repositories."""
from pathlib import Path
import configparser,os,shutil,subprocess,sys,tempfile
assert os.geteuid()==0
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
definition=Path(sys.argv[1] if len(sys.argv)>1 else '/etc/flatpak/remotes.d/flathub.flatpakrepo')
with tempfile.TemporaryDirectory(prefix='native-flatpak-defaults-',dir='/var/tmp') as temp:
    base=Path(temp)
    data=base/'data';config=base/'config';installation=base/'installation'
    (data/'remotes.d').mkdir(parents=True);(config/'remotes.d').mkdir(parents=True)
    target=config/'remotes.d/flathub.flatpakrepo'
    shutil.copy2(definition,target)
    env=os.environ.copy()
    env.update(FLATPAK_SYSTEM_DIR=str(installation),FLATPAK_CONFIG_DIR=str(config),FLATPAK_DATA_DIR=str(data))
    def call(*args):
        # No network is available to registration/removal. No helper, store or
        # user repository participates in these root-run temporary databases.
        return subprocess.check_output(['unshare','--net','flatpak','--system',*args],
            env=env,text=True,stderr=subprocess.STDOUT,timeout=20)
    def state():
        result=configparser.ConfigParser(interpolation=None)
        result.read(installation/'repo/config')
        return result
    assert 'flathub\thttps://dl.flathub.org/repo/' in call('remotes','--columns=name,url')
    current=state()
    assert current['remote "flathub"'].getboolean('gpg-verify')
    assert current['remote "flathub"'].getboolean('gpg-verify-summary')
    assert (installation/'repo/flathub.trustedkeys.gpg').stat().st_size>0
    assert 'flathub' in current['core']['xa.applied-remotes'].split(';')
    call('remote-modify','--url=https://example.invalid/qa-custom','--disable','flathub')
    shutil.copy2(definition,target)
    output=call('remotes','--show-disabled','--columns=name,url,options')
    assert 'https://example.invalid/qa-custom' in output and 'disabled' in output
    call('remote-delete','flathub')
    assert not call('remotes','--show-disabled','--columns=name').strip()
    # Replacing the packaged file does not undo an explicit removal.
    shutil.copy2(definition,target)
    assert not call('remotes','--show-disabled','--columns=name').strip()
    shutil.copy2(definition,data/'remotes.d/qa-extra.flatpakrepo')
    assert call('remotes','--columns=name').strip()=='qa-extra'
    call('remote-delete','qa-extra')
    assert not call('remotes','--show-disabled','--columns=name').strip()
    # A fresh installation honors the administrator's /etc-style override.
    env['FLATPAK_SYSTEM_DIR']=str(base/'override-installation')
    # The default is a Debian conffile, with no competing /usr definition.
    (config/'remotes.d/flathub.flatpakrepo').write_text(
        definition.read_text().replace('Url=https://dl.flathub.org/repo/',
                                       'Url=https://example.invalid/admin-override'))
    output=call('remotes','--columns=name,url')
    assert 'flathub\thttps://example.invalid/admin-override' in output,output
print('PASS: real Flatpak registered the default offline with signature verification and a key; preserved custom URL/disabled state; honored administrator configuration and additional sources; and did not re-add deleted sources after metadata replacement')
