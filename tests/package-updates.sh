#!/bin/bash
# Only a disposable installed QEMU guest. Repository prepared by build-apt-fixture.py.
set -euo pipefail
case ${1:?setup, verify, failure or cleanup} in
setup)
    install -m 644 /var/tmp/saffron-apt-qa/qa-key.gpg /etc/apt/keyrings/saffron-qa.gpg
    printf '%s\n' 'deb [signed-by=/etc/apt/keyrings/saffron-qa.gpg] file:/var/tmp/saffron-apt-qa ./' > /etc/apt/sources.list.d/saffron-qa.list
    dpkg -i /var/tmp/saffron-apt-qa/saffron-qa-upgrade_1.deb /var/tmp/saffron-apt-qa/saffron-qa-held_1.deb
    apt-mark hold saffron-qa-held
    ;;
verify)
    test "$(dpkg-query -W -f='${Version}' saffron-qa-upgrade)" = 2
    test "$(dpkg-query -W -f='${Version}' saffron-qa-dependency)" = 1
    test "$(dpkg-query -W -f='${Version}' saffron-qa-held)" = 1
    test -z "$(dpkg --audit)"
    debconf-show grub-efi-amd64 | grep -q 'grub2/update_nvram: false'
    debconf-show grub-efi-amd64 | grep -q 'grub2/force_efi_extra_removable: false'
    echo 'PASS: signed APT repository upgraded a package and installed its new dependency; held package stayed unchanged; GRUB policy intact'
    ;;
failure)
    printf '%s\n' 'deb [signed-by=/etc/apt/keyrings/saffron-qa.gpg] file:/var/tmp/does-not-exist-saffron-qa ./' > /etc/apt/sources.list.d/saffron-qa-broken.list
    trap 'rm -f /etc/apt/sources.list.d/saffron-qa-broken.list' EXIT
    if /usr/libexec/saffron-online-install --packages-only >/var/tmp/saffron-apt-failure.log 2>&1; then exit 1; fi
    grep -q 'Debian package updates did not finish' /var/tmp/saffron-apt-failure.log
    test ! -L /etc/system-update
    test ! -L /system-update
    echo 'PASS: missing package index stops the upgrade and does not schedule a restart'
    ;;
cleanup)
    apt-mark unhold saffron-qa-held
    dpkg --purge saffron-qa-upgrade saffron-qa-held saffron-qa-dependency
    rm -f /etc/apt/sources.list.d/saffron-qa.list /etc/apt/keyrings/saffron-qa.gpg
    ;;
*) exit 2 ;;
esac
