#!/bin/bash
# Disposable SaffronCore VM ONLY; invoked by scripts/vm.py run-script.
set -euo pipefail
trap 'echo "FAIL: offline check at line $LINENO: $BASH_COMMAND" >&2' ERR
stage=${1:?Use prepare, verify, corrupt, verify-failure, or recovery-entry}
case "$stage" in
prepare)
    dpkg -i /tmp/saffroncore-recovery-update.deb
    test ! -e /system-update
    systemd-analyze verify /usr/lib/systemd/system/saffroncore-offline-update.service
    desktop-file-validate /usr/share/applications/org.saffroncore.SystemUpdate.desktop
    before=$(dpkg-query -W -f='${Version}' saffroncore-desktop)
    echo "$before" > /tmp/saffroncore-before
    # A missing SaffronCore application must be restored by the actual offline boot.
    rm -- /usr/share/saffroncore/welcome.py
    printf '\n# offline preservation test\n' >> /etc/xdg/autostart/org.saffroncore.Welcome.desktop
    # Do not steal PackageKit's offline marker or start without authorization.
    ln -s /var/lib/PackageKit/prepared-update /system-update
    if saffroncore-system-update --prepare >/tmp/foreign-marker.log 2>&1; then exit 1; fi
    test "$(readlink /system-update)" = /var/lib/PackageKit/prepared-update
    rm -- /system-update
    if runuser -u pilot -- /usr/libexec/saffroncore-offline-update prepare >/tmp/nonroot.log 2>&1; then exit 1; fi
    saffroncore-system-update --prepare
    test "$(dpkg-query -W -f='${Version}' saffroncore-desktop)" = "$before"
    test "$(readlink /etc/system-update)" = /var/lib/saffroncore-offline-update/pending
    saffroncore-system-update --cancel
    test ! -L /system-update
    test ! -L /etc/system-update
    saffroncore-system-update --prepare
    # The transfer source is deliberately removed before the reboot.
    rm -- /tmp/saffroncore-recovery-update.deb
    printf 'PASS: package install, unit, authorization, foreign marker, stage, cancel, USB-source independence\n'
    ;;
verify)
    python3 - <<'PY'
import json
from pathlib import Path
s=json.loads(Path('/var/lib/saffroncore-offline-update/status.json').read_text())
assert s['phase']=='complete', s
assert s['boot_id'] != Path('/proc/sys/kernel/random/boot_id').read_text().strip(), 'Did not finish the second reboot'
print(s)
PY
    test ! -L /system-update
    test ! -L /etc/system-update
    test "$(dpkg-query -W -f='${Version}' saffroncore-desktop)" = "${SAFFRONCORE_EXPECTED_VERSION:-1.2.0}"
    test "$(dpkg-query -W -f='${db:Status-Status}' saffroncore-desktop)" = installed
    test -s /usr/share/saffroncore/welcome.py
    grep -qx '# offline preservation test' /etc/xdg/autostart/org.saffroncore.Welcome.desktop
    grep -qx "SAFFRONCORE_VERSION=${SAFFRONCORE_EXPECTED_VERSION:-1.2.0}" /etc/saffroncore-release
    test -z "$(dpkg --audit)"
    systemctl is-active --quiet gdm.service
    printf 'PASS: actual offline boot completed and rebooted normally; files restored, config kept, package database clean\n'
    ;;
corrupt)
    saffroncore-system-update --prepare
    printf 'damage' >> /var/lib/saffroncore-offline-update/pending/saffroncore-desktop.deb
    ;;
verify-failure)
    python3 - <<'PY'
import json
from pathlib import Path
s=json.loads(Path('/var/lib/saffroncore-offline-update/status.json').read_text())
assert s['phase']=='failed', s
assert s['boot_id'] != Path('/proc/sys/kernel/random/boot_id').read_text().strip()
PY
    test ! -L /system-update
    systemctl is-active --quiet gdm.service
    grep -q 'Update package is damaged' /var/log/saffroncore-offline-update.log
    test ! -L /etc/system-update
    test -z "$(dpkg --audit)"
    printf 'PASS: corrupted staged payload rejected, normal startup restored, no update loop\n'
    ;;
recovery-entry)
    # QA-only GRUB entry using the installed kernel. No ISO or boot-order change.
    kernel=$(readlink -f /vmlinuz)
    initrd=$(readlink -f /initrd.img)
    root_uuid=$(findmnt -no UUID /)
    cat > /etc/grub.d/41_saffroncore_qa <<EOF
#!/bin/sh
cat <<'MENU'
menuentry 'SaffronCore password recovery QA' --id saffroncore-password-qa {
    search --no-floppy --fs-uuid --set=root $root_uuid
    linux $kernel root=UUID=$root_uuid rw init=/bin/bash
    initrd $initrd
}
MENU
EOF
    chmod 755 /etc/grub.d/41_saffroncore_qa
    update-grub
    # Deliberately lock and expire the test account before password recovery.
    passwd -l pilot
    chage -E 1 pilot
    grub-reboot saffroncore-password-qa
    ;;
*) exit 2 ;;
esac
