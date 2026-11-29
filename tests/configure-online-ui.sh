#!/bin/bash
# Disposable guest only; local HTTPS fixture, no production credentials.
set -euo pipefail
user=${1:-pilot}
home=$(getent passwd "$user" | cut -d: -f6)
install -d -m 700 -o "$user" -g "$user" "$home/.config/saffron-updates"
printf '%s\n' '{"url":"https://10.0.2.2:8443/releases.txt","channel":"testing"}' > "$home/.config/saffron-updates/settings.json"
chown "$user:$user" "$home/.config/saffron-updates/settings.json"
chmod 600 "$home/.config/saffron-updates/settings.json"
