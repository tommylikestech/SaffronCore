#!/usr/bin/env bash
# Run as root after logging into an unencrypted BIOS or UEFI test install.
set -euo pipefail
trap 'echo "FAIL: installed smoke check at line $LINENO: $BASH_COMMAND" >&2' ERR
TEST_USER=${1:-pilot}
export LC_ALL=C
test "$(findmnt -n -o FSTYPE /)" = ext4
if grep -qw 'boot=live' /proc/cmdline; then exit 1; fi
if getent passwd saffroncore; then exit 1; fi
test "$(passwd -S "$TEST_USER" | awk '{print $2}')" = P
test "$(passwd -S root | awk '{print $2}')" = L
if grep -Rqs 'NOPASSWD' /etc/sudoers /etc/sudoers.d; then exit 1; fi
if [[ -f /etc/gdm3/daemon.conf ]] && grep -Eq '^AutomaticLoginEnable[[:space:]]*=[[:space:]]*[Tt]rue' /etc/gdm3/daemon.conf; then exit 1; fi
if [[ $(cat /etc/X11/default-display-manager) == /usr/bin/sddm ]]; then
    python3 - <<'PY'
import configparser
from pathlib import Path
config=configparser.ConfigParser(strict=False)
config.optionxform=str
files=[*sorted(Path('/usr/lib/sddm/sddm.conf.d').glob('*.conf')),
       *sorted(Path('/etc/sddm.conf.d').glob('*.conf')),Path('/etc/sddm.conf')]
config.read([str(path) for path in files])
assert not config.get('Autologin','User',fallback='').strip(), 'Unexpected installed automatic login'
assert config.get('General','DisplayServer',fallback='')=='wayland'
assert config.get('Theme','Current',fallback='')=='saffroncore'
print('PASS: installed SaffronCore Wayland greeter requires password login')
PY
fi
test -s /etc/machine-id
test -s /boot/grub/grub.cfg
systemctl is-enabled --quiet fstrim.timer
for package in live-boot live-config live-config-systemd calamares calamares-settings-debian; do
    status=$(dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null || true)
    test "$status" != installed
done
if grep -RsEq '^[^#]*cdrom:' /etc/apt/sources.list /etc/apt/sources.list.d; then exit 1; fi
grep -Rq 'https://security.debian.org/debian-security' /etc/apt/sources.list /etc/apt/sources.list.d
grep -Rq 'trixie-updates' /etc/apt/sources.list /etc/apt/sources.list.d
findmnt -o TARGET,SOURCE,FSTYPE --target /
swapon --show
if [[ -d /sys/firmware/efi ]]; then
    loader=SaffronCore
    identity=/etc/default/grub.d/zz-saffroncore-loader.cfg
    if [[ -f $identity ]]; then
        loader=$(sed -n 's/^GRUB_DISTRIBUTOR="\([A-Za-z0-9-]*\)"$/\1/p' "$identity")
        [[ $loader == SaffronCore || $loader == SaffronCore-* ]]
    fi
    test -s "/boot/efi/EFI/$loader/shimx64.efi" || test -s /boot/efi/EFI/Saffron/shimx64.efi
    mokutil --sb-state
    cat /sys/kernel/security/lockdown
    findmnt -o TARGET,SOURCE,FSTYPE --target /boot/efi
    efibootmgr
else
    test -d /boot/grub/i386-pc
    printf 'BIOS bootloader installed\n'
fi
printf 'PASS: disk install, account separation, password policy, bootloader, Debian sources, live installer removal\n'
