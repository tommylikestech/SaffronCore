#!/bin/bash
# Disposable installed VM only; verify interoperability with PackageKit.
set -euo pipefail
helper=/usr/libexec/saffron-offline-update
before=$(dpkg-query -W -f='${Version}' saffron-desktop)
"$helper" prepare
pkcon offline-cancel
test "$(readlink /etc/system-update)" = /var/lib/saffron-offline-update/pending
test ! -L /system-update
ln -s /var/lib/PackageKit/prepared-update /system-update
"$helper" run
test ! -L /etc/system-update
test "$(readlink /system-update)" = /var/lib/PackageKit/prepared-update
test "$(dpkg-query -W -f='${Version}' saffron-desktop)" = "$before"
rm /system-update
"$helper" prepare
"$helper" cancel
test ! -L /etc/system-update
echo 'PASS: PackageKit cancellation preserves Saffron scheduling; a later foreign schedule is preserved and Saffron yields without installing'
