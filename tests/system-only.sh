#!/bin/bash
# Disposable VM, old installed package + current helper, verified /tmp/ota input.
# Prove system preparation does not run Debian maintenance.
set -euo pipefail
test "$(cat /sys/class/dmi/id/sys_vendor)" = QEMU
before=$(dpkg-query -W -f='${Package} ${Version}\n' | grep -v '^saffroncore-recovery-update ')
printf '%s\n' 'deb file:/var/tmp/nonexistent-saffroncore-repo ./' > /etc/apt/sources.list.d/saffroncore-check-isolation.list
trap 'rm -f /etc/apt/sources.list.d/saffroncore-check-isolation.list' EXIT
/usr/libexec/saffroncore-online-install --system-only /tmp/ota
after=$(dpkg-query -W -f='${Package} ${Version}\n' | grep -v '^saffroncore-recovery-update ')
test "$before" = "$after"
test "$(dpkg-query -W -f='${Version}' saffroncore-recovery-update)" = "${1:-1.3.1}"
test -L /etc/system-update
echo 'PASS: system-only preparation succeeds without APT index refresh or any other package version changes'
