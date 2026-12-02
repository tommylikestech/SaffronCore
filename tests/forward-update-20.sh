#!/bin/bash
# Disposable VM: the next updater must install independently of current Home.
set -euo pipefail
test "$(cat /sys/class/dmi/id/sys_vendor)" = QEMU
current=$(dpkg-query -W -f='${Version}' saffroncore-home)
test "$current" = "$(dpkg-query -W -f='${Version}' saffroncore-desktop)"
work=$(mktemp -d /var/tmp/saffroncore-forward-update-XXXXXX)
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/package"
dpkg-deb -R /var/tmp/current-updater.deb "$work/package"
sed -i "s/^Version: .*/Version: $current+next-test/" "$work/package/DEBIAN/control"
dpkg-deb --build --root-owner-group "$work/package" "$work/next.deb" >/dev/null
apt-get --simulate --no-remove install "$work/next.deb" > "$work/plan"
python3 - "$work/plan" <<'PY'
from pathlib import Path
import sys
lines=Path(sys.argv[1]).read_text().splitlines()
changes=[line.split() for line in lines if line.split() and line.split()[0] in ('Inst','Conf','Remv')]
assert changes
assert all(row[0]!='Remv' and row[1].split(':')[0]=='saffroncore-recovery-update' for row in changes), changes
print('PASS: next updater dependency plan changes only the updater; installed Home and desktop stay intact')
PY
apt-get check >/dev/null
