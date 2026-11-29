#!/bin/bash
# Disposable VM ONLY. Creates and removes a dedicated test account.
set -euo pipefail
name=saffroncore-qa-login
if getent passwd "$name" >/dev/null; then echo 'Fixture account already exists' >&2; exit 1; fi
if saffroncore-account-repair root >/tmp/root-repair-rejection.txt 2>&1; then exit 1; fi
grep -q 'not root or service accounts' /tmp/root-repair-rejection.txt
useradd -m -s /bin/bash "$name"
cleanup() {
    loginctl terminate-user "$name" || true
    sleep 1
    userdel --remove "$name"
}
trap cleanup EXIT
chage -E 1 "$name"
printf '%s\n' 'SaffronCoreQaLogin42' 'SaffronCoreQaLogin42' | saffroncore-account-repair "$name"
test "$(passwd -S "$name" | awk '{print $2}')" = P
chage -l "$name" | grep -q 'Account expires.*never'
printf '%s\n' 'SaffronCoreQaLogin42' | runuser -u pilot -- su "$name" -c 'id -un' > /tmp/repaired-login-name.txt
grep -qx "$name" /tmp/repaired-login-name.txt
test "$(passwd -S root | awk '{print $2}')" = L
printf 'PASS: helper refuses root, resets a locked/expired human account, and PAM login succeeds; root stays locked\n'
