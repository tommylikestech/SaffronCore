#!/usr/bin/python3 -I
"""Switch the SaffronCore desktop to the 2.2 application set."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

# Also read by prepare-image-profile.py. No removals by prefix and no autoremove.
REPLACEMENTS = """thunar thunar-archive-plugin xarchiver xfce4-terminal mousepad galculator ristretto qpdfview orage
gparted gvfs gvfs-backends network-manager-applet nm-connection-editor x11-xserver-utils guvcview thunar-volman tumbler qdirstat mpv qtwayland5""".split()
LEGACY = """nautilus nautilus-data gnome-sushi gnome-calculator gnome-calendar gnome-characters
gnome-clocks gnome-connections gnome-console gnome-contacts gnome-disk-utility gnome-font-viewer
gnome-logs gnome-maps gnome-snapshot gnome-system-monitor gnome-text-editor gnome-user-share gnome-weather
baobab loupe papers papers-common totem totem-common totem-plugins file-roller simple-scan yelp gnome-bluetooth-sendto network-manager-gnome""".split()


# Include leftovers from upgraded desktops. Keep PAM and the secret service.
LEGACY += """gnome-online-accounts gnome-desktop3-data gnome-icon-theme gnome-menus
gnome-bluetooth-3-common libgnome-bluetooth-3.0-13 libgnome-bluetooth-ui-3.0-13
gir1.2-gnomebluetooth-3.0 gir1.2-gnomedesktop-4.0 libgnome-desktop-3-20t64
libgnome-desktop-4-2t64 libgnome-bg-4-2t64 libgnome-rr-4-2t64 libgnome-autoar-0-0
libnautilus-extension4 gir1.2-evince-3.0 gir1.2-totem-1.0 gir1.2-totemplparser-1.0
libtotem0 libtotem-plparser18 libtotem-plparser-common tracker-extract tinysparql
localsearch tecla evolution-data-server libecal-2.0-3 libgweather-4-0t64
libgweather-4-common libgoa-backend-1.0-2 gir1.2-gweather-4.0 libfolks-eds26
evolution-ews-core grilo-plugins-0.3 libgrilo-0.3-0 rygel-tracker rygel rygel-playbin
rygel-renderer rygel-mediathek rygel-gst-launch rygel-ruih libedataserverui-1.2-4t64
libedataserverui4-1.0-0t64 libedata-cal-2.0-2t64""".split()
PROTECTED = {'saffroncore-native-desktop', 'saffroncore-native-session', 'sddm',
             'network-manager-applet', 'nm-connection-editor', 'bluez', 'bluez-obexd',
             'gnome-keyring', 'gnome-keyring-pkcs11', 'libpam-gnome-keyring',
             'pinentry-gnome3', 'gsettings-desktop-schemas', 'gnome-themes-extra-data',
             'polkitd', 'mate-polkit', 'malcontent', 'malcontent-gui'}


def check_plan(preview, remove):
    expected = set(remove)
    if expected.intersection(PROTECTED) or not expected.issubset(LEGACY):
        raise ValueError('Package selection includes a protected or unknown dependency.')
    changes = set()
    for row in preview.splitlines():
        if row.startswith(('Purg ', 'Inst ')):
            raise ValueError('Unexpected APT installation or purge.')
        if row.startswith('Remv '):
            changes.add(row.split()[1].split(':')[0])
    if changes != expected:
        raise ValueError('Unexpected APT changes: ' + ' '.join(sorted(changes ^ expected)))


def output(*args):
    return subprocess.check_output(args, text=True, env=dict(os.environ, LC_ALL='C'))


def installed():
    rows = output('dpkg-query','-W','-f=${Package} ${db:Status-Status} ${Version}\\n')
    return {name:version for name, status, version in (row.split() for row in rows.splitlines()
            if len(row.split()) == 3) if status == 'installed'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true', help='Install replacements, then review the removal list')
    parser.add_argument('--restore', action='store_true', help='Reinstall removed applications from APT')
    args = parser.parse_args()
    if args.apply and args.restore:
        parser.error('choose a single action')
    if os.geteuid() != 0:
        parser.error('run this script with sudo')
    before = installed()
    versions = {before.get(name) for name in ('saffroncore-native-desktop', 'saffroncore-core',
                                              'saffroncore-native-session', 'saffroncore-home')}
    if len(versions) != 1 or versions != {'2.2.0'}:
        sys.exit('Finish installing SaffronCore 2.2 before switching apps.')
    if os.path.lexists('/system-update'):
        sys.exit('Finish or cancel your pending system update before changing the installed apps.')
    state = Path('/var/lib/saffroncore/native-apps.json')

    def history():
        record = {}
        for filename in (state.with_name('beta4-apps.json'), state):
            if filename.is_file():
                data = json.loads(filename.read_text())
                if not isinstance(data, dict) or not set(data).issubset(LEGACY):
                    sys.exit('Unknown application history. No changes made.')
                record.update(data)
        return record

    install = ['apt-get','--no-install-recommends','--no-remove','--no-upgrade','install']
    if args.restore:
        plan = history()
        if not plan:
            sys.exit('No app transition recorded.')
        subprocess.run([*install,*plan],check=True)
        print('Previous apps restored. Additional tools and preferences have been kept.')
        return
    if not all(Path('/usr/share/saffroncore',file).is_file() for file in ('monitor.py','clock.py')):
        sys.exit('Upgrade to 2.2 first.')
    if 'network-manager-gnome' in output('dpkg-query','-W','-f=${Depends}','saffroncore-native-session'):
        sys.exit('Install the repaired native session first.')
    remove = sorted(set(before).intersection(LEGACY))
    print('Replacements:', ' '.join(REPLACEMENTS))
    print('Installed apps selected for removal:', ' '.join(remove) or 'none')
    if not remove and set(REPLACEMENTS).issubset(before):
        print('The native app switch is already complete.')
        return
    print('Retaining login, saved credentials, authentication prompts and shared toolkit dependencies.')
    print('GNOME Online Accounts, background indexing and media sharing will stop if installed.')
    print('Back up personal data first. Export calendar, contact and alarm data before switching.')
    print('App data is not imported automatically. Some optional utilities have no direct replacement.')
    print('Save your work. Run from an independent terminal such as Xfce Terminal or a text console.')
    if not args.apply:
        print('Preview only. Use --apply to continue.')
        return
    # Do not remove the terminal running this transaction. kgx is from gnome-console.
    pid = os.getppid()
    while pid > 1:
        path = Path('/proc')/str(pid)
        if (path/'comm').read_text().strip() == 'kgx':
            sys.exit('From Console, first run sudo apt-get install xfce4-terminal. Open Xfce Terminal and retry there.')
        pid = int((path/'stat').read_text().rsplit(') ',1)[1].split()[1])
    subprocess.run([*install, *REPLACEMENTS],check=True)
    if not set(REPLACEMENTS).issubset(installed()):
        sys.exit('Replacements incomplete. No applications removed.')
    if not remove:
        return
    command = ['apt-get','-o','APT::Get::AutomaticRemove=false','remove',*remove]
    preview = output(*command,'--simulate')
    try:
        check_plan(preview, remove)
    except ValueError as error:
        sys.exit(str(error) + ' No apps removed.')
    print('Only the following packages will be removed:', ' '.join(remove))
    if input('Type SWITCH to remove these apps, or press Enter to keep them. ') != 'SWITCH':
        print('Kept the existing applications.')
        return
    state.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
    old = history()
    old.update({name:before[name] for name in remove})
    temporary = state.with_suffix('.tmp')
    temporary.write_text(json.dumps(old, indent=2)+'\n')
    temporary.replace(state)
    subprocess.run(command,check=True)
    after = installed()
    if set(before)-set(after) != set(remove) or set(after).intersection(LEGACY):
        sys.exit('Package selection changed. Check the APT history.')
    subprocess.run(['apt-get','check'],check=True)
    print('Done. Sign out and back in to refresh the App Library and Shelf.')


if __name__ == '__main__':
    main()
