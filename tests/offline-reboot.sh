#!/bin/sh
# Disposable VM only: let the guest-agent report before systemd stops it.
nohup sh -c 'sleep 2; systemctl reboot' >/tmp/saffroncore-qa-reboot.log 2>&1 </dev/null &
