#!/usr/bin/python3
"""Explicit native app transition for an installed SaffronCore Beta 4 desktop."""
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
    if not all(before.get(name) == '2.2.0~beta4' for name in
               ('saffroncore-native-desktop', 'saffroncore-core', 'saffroncore-native-session', 'saffroncore-home')):
        sys.exit('Only the native SaffronCore Beta 4 desktop is supported.')
    state = Path('/var/lib/saffroncore/beta4-apps.json')
    install = ['apt-get','--no-install-recommends','--no-remove','--no-upgrade','install']
    if args.restore:
        if not state.is_file():
            sys.exit('No app transition recorded.')
        plan = json.loads(state.read_text())
        assert set(plan).issubset(LEGACY)
        if plan:
            subprocess.run([*install,*plan],check=True)
        print('Previous apps restored. Additional tools and preferences have been kept.')
        return
    if not all(Path('/usr/share/saffroncore',file).is_file() for file in ('monitor.py','clock.py')):
        sys.exit('Run the desktop repair first.')
    if 'network-manager-gnome' in output('dpkg-query','-W','-f=${Depends}','saffroncore-native-session'):
        sys.exit('Install the repaired native session first.')
    remove = sorted(set(before).intersection(LEGACY))
    print('Replacements:', ' '.join(REPLACEMENTS))
    print('Installed apps selected for removal:', ' '.join(remove) or 'none')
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
    changes = {row.split()[1].split(':')[0] for row in preview.splitlines()
               if row.startswith(('Remv ', 'Purg ', 'Inst '))}
    if changes != set(remove) or 'Inst ' in preview or 'Purg ' in preview:
        sys.exit('Unexpected APT changes. No apps removed. Check the installed packages.')
    print('Only the following packages will be removed:', ' '.join(remove))
    if input('Type SWITCH to remove these apps, or press Enter to keep them. ') != 'SWITCH':
        print('Kept the existing applications.')
        return
    state.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
    old = json.loads(state.read_text()) if state.exists() else {}
    old.update({name:before[name] for name in remove})
    temporary = state.with_suffix('.tmp')
    temporary.write_text(json.dumps(old, indent=2)+'\n')
    temporary.replace(state)
    subprocess.run(command,check=True)
    after = installed()
    if set(before)-set(after) != set(remove):
        sys.exit('Package selection changed. Check the APT history.')
    subprocess.run(['apt-get','check'],check=True)
    print('Done. Sign out and back in to refresh the App Library and Shelf.')


if __name__ == '__main__':
    main()
