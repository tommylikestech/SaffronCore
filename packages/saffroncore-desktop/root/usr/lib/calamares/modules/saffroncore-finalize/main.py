"""Finalize only the installer target; never alter the live host."""
from pathlib import Path
import libcalamares


def run():
    target = libcalamares.globalstorage.value('rootMountPoint')
    if not target or target == '/' or not Path(target).is_mount():
        return ('Invalid installation target', 'SaffronCore refused to configure a non-mounted target.')
    root = Path(target)
    (root / 'etc/apt/sources.list').write_text(
        'deb https://deb.debian.org/debian trixie main contrib non-free non-free-firmware\n'
        'deb https://deb.debian.org/debian trixie-updates main contrib non-free non-free-firmware\n'
        'deb https://security.debian.org/debian-security trixie-security main contrib non-free non-free-firmware\n'
    )
    # Remove only live-build's generated duplicate/media sources.
    for name in ('base.list', 'debian-live-media.list'):
        (root / 'etc/apt/sources.list.d' / name).unlink(missing_ok=True)
    for cmd in (['dconf', 'update'], ['systemctl', 'enable', 'fstrim.timer']):
        result = libcalamares.utils.target_env_call(cmd)
        if result != 0:
            return ('Could not finish system configuration', 'Command failed: ' + ' '.join(cmd))
    return None
