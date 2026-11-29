#!/bin/bash
# Disposable Saffron VM ONLY; invoked by scripts/vm.py run-script.
set -euo pipefail
trap 'echo "FAIL: offline check at line $LINENO: $BASH_COMMAND" >&2' ERR
stage=${1:?Use prepare, verify, corrupt, verify-failure, or recovery-entry}
case "$stage" in
prepare)
    dpkg -i /tmp/saffron-recovery-update.deb
    test ! -e /system-update
    systemd-analyze verify /usr/lib/systemd/system/saffron-offline-update.service
    desktop-file-validate /usr/share/applications/org.saffron.SystemUpdate.desktop
    before=$(dpkg-query -W -f='${Version}' saffron-desktop)
    echo "$before" > /tmp/saffron-before
    # A missing Saffron application must be restored by the actual offline boot.
    rm -- /usr/share/saffron/welcome.py
    printf '\n# offline preservation test\n' >> /etc/xdg/autostart/org.saffron.Welcome.desktop
    # Do not steal PackageKit's offline marker or start without authorization.
    ln -s /var/lib/PackageKit/prepared-update /system-update
    if saffron-system-update --prepare >/tmp/foreign-marker.log 2>&1; then exit 1; fi
    test "$(readlink /system-update)" = /var/lib/PackageKit/prepared-update
    rm -- /system-update
    if runuser -u pilot -- /usr/libexec/saffron-offline-update prepare >/tmp/nonroot.log 2>&1; then exit 1; fi
    saffron-system-update --prepare
    test "$(dpkg-query -W -f='${Version}' saffron-desktop)" = "$before"
    test "$(readlink /etc/system-update)" = /var/lib/saffron-offline-update/pending
    saffron-system-update --cancel
    test ! -L /system-update
    test ! -L /etc/system-update
    saffron-system-update --prepare
    # The transfer source is deliberately removed before the reboot.
    rm -- /tmp/saffron-recovery-update.deb
    printf 'PASS: package install, unit, authorization, foreign marker, stage, cancel, USB-source independence\n'
    ;;
verify)
    python3 - <<'PY'
import json
from pathlib import Path
s=json.loads(Path('/var/lib/saffron-offline-update/status.json').read_text())
assert s['phase']=='complete', s
assert s['boot_id'] != Path('/proc/sys/kernel/random/boot_id').read_text().strip(), 'Did not finish the second reboot'
print(s)
PY
    test ! -L /system-update
    test ! -L /etc/system-update
    test "$(dpkg-query -W -f='${Version}' saffron-desktop)" = "${SAFFRON_EXPECTED_VERSION:-1.2.0}"
    test "$(dpkg-query -W -f='${db:Status-Status}' saffron-desktop)" = installed
    test -s /usr/share/saffron/welcome.py
    grep -qx '# offline preservation test' /etc/xdg/autostart/org.saffron.Welcome.desktop
    grep -qx "SAFFRON_VERSION=${SAFFRON_EXPECTED_VERSION:-1.2.0}" /etc/saffron-release
    test -z "$(dpkg --audit)"
    systemctl is-active --quiet gdm.service
    printf 'PASS: actual offline boot completed and rebooted normally; files restored, config kept, package database clean\n'
    ;;
corrupt)
    saffron-system-update --prepare
    printf 'damage' >> /var/lib/saffron-offline-update/pending/saffron-desktop.deb
    ;;
verify-failure)
    python3 - <<'PY'
import json
from pathlib import Path
s=json.loads(Path('/var/lib/saffron-offline-update/status.json').read_text())
assert s['phase']=='failed', s
assert s['boot_id'] != Path('/proc/sys/kernel/random/boot_id').read_text().strip()
PY
    test ! -L /system-update
    systemctl is-active --quiet gdm.service
    grep -q 'Update package is damaged' /var/log/saffron-offline-update.log
    test ! -L /etc/system-update
    test -z "$(dpkg --audit)"
    printf 'PASS: corrupted staged payload rejected, normal startup restored, no update loop\n'
    ;;
recovery-entry)
    # QA-only GRUB entry using the installed kernel. No ISO or boot-order change.
    kernel=$(readlink -f /vmlinuz)
    initrd=$(readlink -f /initrd.img)
    root_uuid=$(findmnt -no UUID /)
    cat > /etc/grub.d/41_saffron_qa <<EOF
#!/bin/sh
cat <<'MENU'
menuentry 'Saffron password recovery QA' --id saffron-password-qa {
    search --no-floppy --fs-uuid --set=root $root_uuid
    linux $kernel root=UUID=$root_uuid rw init=/bin/bash
    initrd $initrd
}
MENU
EOF
    chmod 755 /etc/grub.d/41_saffron_qa
    update-grub
    # Deliberately lock and expire the test account before password recovery.
    passwd -l pilot
    chage -E 1 pilot
    grub-reboot saffron-password-qa
    ;;
*) exit 2 ;;
esac
