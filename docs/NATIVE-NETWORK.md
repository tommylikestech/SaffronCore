# Native networking in SaffronCore Home

The native session uses NetworkManager for Ethernet and Wi-Fi. Home is the
settings application; the Shelf's Control Center opens the appropriate native
Home panel. NetworkManager and polkit retain their normal authorization rules.
The desktop does not install a permissive network-control policy.

## Wi-Fi

Home lists nearby networks, signal strength, security and connection status.
It supports connecting, disconnecting, radio control, explicit scans, searching
and forgetting an inactive saved connection. Details include frequency and the
active connection's IP addresses. Multiple adapters have a selector. Unsupported
hardware, a blocked radio and service loss have separate states.

New Personal, WPA3 Personal, Enhanced Open and open connections use NetworkManager's
normal activation API. Home confirms new connections and identifies unencrypted
networks. A new profile is restricted to the current user. Saved profiles are
reused without rewriting their security, IP or certificate configuration.

Debian's `nm-applet` supplies the established password/secret agent and login
keyring integration. Home never receives, writes or logs the Wi-Fi password.
New personal profiles use agent-owned secrets. The native session target starts
the agent as a user service, with a bounded restart policy. Agent failure does
not end the desktop session. Home disables new password-dependent connections
while that agent is unavailable and updates when it returns.

Hidden networks, enterprise certificate/identity setup, VPNs and choosing among
multiple saved profiles still use the NetworkManager connection editor through
Home's advanced-settings link. These workflows are not replaced with incomplete
certificate controls. Full integrated advanced-network settings remain a future
stage of native Home parity.

## Asynchronous operations and lifecycle

The libnm client and all mutations are asynchronous. Model changes coalesce over
80 ms; there is no recurring scan timer. Home requests one scan per detected
adapter on opening, then scans only on explicit request. Observations are bounded
to 16 adapters and 128 access points/profiles per adapter; the connected access
point remains included. A new activation is tracked by its own active-connection
object, so the old connection's disconnect events cannot falsely fail a switch.

Targets and profile identities are revalidated before mutations. The selected
profile must still be compatible, and an active profile cannot be forgotten.
Forget has a second confirmation. NetworkManager performs deletion and notifies
the secret agent to remove that profile's credentials.

The panel closes its signal subscriptions, watches and timers. Closing Home does
not cancel a connection already handed to NetworkManager; this is stated in the
panel. An explicit Cancel connection disconnects the current activation. Request
timeouts explain that NetworkManager may still complete, rather than claiming
that an underlying operation was rolled back.

## Verification boundary

Development tests use real NetworkManager, polkit, libnm, the secret agent,
keyring, wpa_supplicant and DHCP on an isolated mac80211_hwsim access point in a
disposable Secure Boot VM. The virtual access point and its private credentials
are QA-only, never desktop package contents. Networking mutations must also be
tested from the actual logged-in graphical session: a process launched by a
guest-management agent need not have an active session's authorization.

This covers the software path, not physical chipset firmware, RF range, roaming,
enterprise deployments or suspend/resume. See `VERIFICATION-2.2.0-native.md` for
the exact checkpoint, failures, artifacts and remaining acceptance gates.

## Upstream interfaces

- [NetworkManager D-Bus API](https://networkmanager.dev/docs/api/latest/)
- [libnm](https://networkmanager.dev/docs/libnm/latest/)
- [NetworkManager applet source](https://gitlab.gnome.org/GNOME/network-manager-applet)

SaffronCore's adapters are original GPL-3.0-or-later code. The installed Debian
packages retain their upstream copyright/license files and corresponding-source
obligations; their code has not been copied into these adapters.
