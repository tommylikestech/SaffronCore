#!/bin/sh
# Disposable UEFI VM only; exercise the same action exposed by System Update.
test "$(cat /sys/class/dmi/id/sys_vendor)" = QEMU || exit 1
nohup sh -c 'sleep 2; saffroncore-system-update --firmware' >/tmp/saffroncore-firmware-qa.log 2>&1 </dev/null &
