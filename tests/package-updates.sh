#!/bin/bash
# Only a disposable installed QEMU guest. Repository prepared by build-apt-fixture.py.
set -euo pipefail
case ${1:?setup, check, verify, failure or cleanup} in
setup)
    install -m 644 /var/tmp/saffroncore-apt-qa/qa-key.gpg /etc/apt/keyrings/saffroncore-qa.gpg
    printf '%s\n' 'deb [signed-by=/etc/apt/keyrings/saffroncore-qa.gpg] file:/var/tmp/saffroncore-apt-qa ./' > /etc/apt/sources.list.d/saffroncore-qa.list
    dpkg -i /var/tmp/saffroncore-apt-qa/saffroncore-qa-upgrade_1.deb /var/tmp/saffroncore-apt-qa/saffroncore-qa-held_1.deb
    apt-mark hold saffroncore-qa-held
    ;;
check)
    /usr/libexec/saffroncore-online-install --check-packages > /var/tmp/saffroncore-package-check.json
    python3 - <<'PY'
import json,subprocess
from pathlib import Path
data=json.loads(Path('/var/tmp/saffroncore-package-check.json').read_text())
assert {p['name'] for p in data['packages']}=={'saffroncore-qa-upgrade','saffroncore-qa-dependency'},data
assert subprocess.check_output(['dpkg-query','-W','-f=${Version}','saffroncore-qa-upgrade'],text=True)=='1'
assert not Path('/system-update').is_symlink() and not Path('/etc/system-update').is_symlink()
print('PASS: package check refreshes lists without installing or scheduling a restart; held package omitted')
PY
    ;;
verify)
    test "$(dpkg-query -W -f='${Version}' saffroncore-qa-upgrade)" = 2
    test "$(dpkg-query -W -f='${Version}' saffroncore-qa-dependency)" = 1
    test "$(dpkg-query -W -f='${Version}' saffroncore-qa-held)" = 1
    test -z "$(dpkg --audit)"
    test ! -L /system-update
    test ! -L /etc/system-update
    debconf-show grub-efi-amd64 | grep -q 'grub2/update_nvram: false'
    debconf-show grub-efi-amd64 | grep -q 'grub2/force_efi_extra_removable: false'
    echo 'PASS: signed APT repository upgraded a package and installed its new dependency; held package stayed unchanged; GRUB policy intact'
    ;;
failure)
    printf '%s\n' 'deb [signed-by=/etc/apt/keyrings/saffroncore-qa.gpg] file:/var/tmp/does-not-exist-saffroncore-qa ./' > /etc/apt/sources.list.d/saffroncore-qa-broken.list
    trap 'rm -f /etc/apt/sources.list.d/saffroncore-qa-broken.list' EXIT
    if /usr/libexec/saffroncore-online-install --packages-only >/var/tmp/saffroncore-apt-failure.log 2>&1; then exit 1; fi
    grep -q 'Debian package updates did not finish' /var/tmp/saffroncore-apt-failure.log
    test ! -L /etc/system-update
    test ! -L /system-update
    echo 'PASS: missing package index stops the upgrade and does not schedule a restart'
    ;;
cleanup)
    apt-mark unhold saffroncore-qa-held
    dpkg --purge saffroncore-qa-upgrade saffroncore-qa-held saffroncore-qa-dependency
    rm -f /etc/apt/sources.list.d/saffroncore-qa.list /etc/apt/keyrings/saffroncore-qa.gpg
    ;;
*) exit 2 ;;
esac
