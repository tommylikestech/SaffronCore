#!/bin/sh
# Read-only system report. No sudo, network access, serial numbers or usernames.
set -u
export LC_ALL=C
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
umask 077
REPORT=$(mktemp "${HOME:-/tmp}/saffroncore-diagnostic.XXXXXXXX.txt") || exit 1
{
    printf 'SAFFRONCORE UPDATE DIAGNOSTIC\n'
    date -u
    printf '\n=== Operating system ===\n'
    cat /etc/os-release /etc/debian_version /etc/saffroncore-release
    uname -srmo
    printf '\n=== Package versions and states ===\n'
    dpkg --print-architecture
    dpkg-query -W -f='${binary:Package}\t${Version}\t${db:Status-Status}\n' \
        saffroncore-desktop gnome-shell python3 python3-gi gir1.2-gtk-4.0 \
        gir1.2-adw-1 dconf-cli gnome-shell-extension-dashtodock \
        gnome-shell-extension-blur-my-shell power-profiles-daemon sudo
    printf '\n=== Pending package operations ===\n'
    dpkg --audit
    printf '\n=== SaffronCore missing or modified files ===\n'
    dpkg --verify saffroncore-desktop
    printf '\n=== Available disk space ===\n'
    df -h / /tmp
    df -i / /tmp
    printf '\n=== Desktop session and preferences ===\n'
    printf 'Desktop: %s; session: %s\n' "${XDG_CURRENT_DESKTOP:-unknown}" "${XDG_SESSION_TYPE:-unknown}"
    cat /etc/dconf/profile/user
    timeout 10 gsettings get org.gnome.shell disable-user-extensions
    timeout 10 gsettings get org.gnome.shell enabled-extensions
    timeout 10 gnome-extensions info saffroncore@saffroncore.local
} > "$REPORT" 2>&1
cat "$REPORT"
printf '\nDiagnostic report saved: %s\n' "$REPORT"
