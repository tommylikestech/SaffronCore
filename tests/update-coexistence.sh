#!/bin/bash
# Disposable installed VM only; verify interoperability with PackageKit.
set -euo pipefail
helper=/usr/libexec/saffroncore-offline-update
before=$(dpkg-query -W -f='${Version}' saffroncore-desktop)
"$helper" prepare
pkcon offline-cancel
test "$(readlink /etc/system-update)" = /var/lib/saffroncore-offline-update/pending
test ! -L /system-update
ln -s /var/lib/PackageKit/prepared-update /system-update
"$helper" run
test ! -L /etc/system-update
test "$(readlink /system-update)" = /var/lib/PackageKit/prepared-update
test "$(dpkg-query -W -f='${Version}' saffroncore-desktop)" = "$before"
rm /system-update
"$helper" prepare
"$helper" cancel
test ! -L /etc/system-update
echo 'PASS: PackageKit cancellation preserves SaffronCore scheduling; a later foreign schedule is preserved and SaffronCore yields without installing'
