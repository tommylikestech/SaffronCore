# Wayland greeter recovery

## Alpha23 development update — December 12

The native profile now uses SDDM with this unprivileged helper and a Weston
Wayland greeter. Actual GNOME-free boot, password login, logout, a second standard
account login and isolated greeter/compositor crash recovery passed in the VM.
An attempted stock root-X11 greeter also failed crash recovery and was rejected.

`src/recovery_budget.h` limits failed launches to three per sixty seconds across
helper processes. It uses a per-UID, mode-0600, owner-checked, regular, singly
linked, bounded cache file with O_NOFOLLOW and an exclusive lock. Boot identity
and CLOCK_BOOTTIME prevent stale wall-clock state from extending a reboot's
budget. A successful greeter clears it. Exhaustion fails closed without launching
children; repairing the configuration and restarting SDDM after sixty seconds
permits recovery. This does not authenticate anyone or bypass PAM.

Real child-process tests cover the budget, missing executables and a symlinked
cache file. An actual permanently failing compositor stopped relaunching and a
subsequent repair/restart restored the greeter. Ctrl+Alt+F3/F6 produced a blank
virtual console in this VM: visible terminal recovery is not yet accepted.
Multiseat budget behavior and physical recovery are unverified.

The exact SDDM version dependency remains a production maintenance gate. These
results do not authorize publishing this development helper as a supported
security-update replacement. The following historical alpha16 description
documents its initial implementation; its unbounded retry/default-GDM statements
were superseded by alpha23.

## Original alpha16 implementation

This optional alpha16 package builds only SDDM's unprivileged Wayland process
launcher from the pinned Debian upstream source. It corrects a reproduced child
crash being reported as successful completion. PAM, the root daemon, password
verification, session activation and the greeter's credential transport are not
changed or rebuilt. It is not a production GDM replacement.

An abnormal greeter exit, failed greeter launch or unexpected compositor exit
reports HELPER_SESSION_ERROR so the existing daemon can recreate the configured
display. Normal greeter completion and deliberate service shutdown retain their
successful exit. Cleanup marks stopping before terminating children, so their
cleanup signals cannot overwrite the intended result. A short event-driven delay
prevents immediate repeated failure from becoming a tight restart loop. Permanent
failure, repeated-crash policy and fallback still require acceptance; this patch
alone is not a complete recovery policy.

The package uses dpkg-divert to retain Debian's original helper at its .distrib
path and restores it on package removal. It does not change the display-manager
selection, touch PAM, restart services, alter accounts or write EFI variables.
Installing/removing it affects the next greeter process only. GDM remains the
default in development; activation is confined to a disposable VM.

The exact SDDM dependency deliberately prevents an unreviewed helper/backend mix.
This is unsuitable for unattended production security upgrades until the patch
is upstreamed/backported or a maintained compatibility policy is established.
Do not include it in a public ISO or update based on alpha16 alone.

Complete upstream archive, Debian patch archive/descriptor, checksums, exact
applied patch, build recipe and licenses are included. Debian's six patches
were reviewed: none changes these launcher sources. The only generated constant
used by this target is its log path; journald logging is enabled. Qt and systemd
remain dynamically linked Debian libraries. There is no setuid binary.

The build extracts the unchanged helper exit-status enum from the pinned Auth.h
into a small licensed header, avoiding the unrelated QML authentication API's
build dependencies. It does not reimplement authentication. The upstream debug
assertion against running as root becomes an explicit runtime rejection in
release builds too. Build dependencies: C++ compiler, CMake, Ninja, Qt 6 Core
development files, pkg-config, libsystemd development files and Debian packaging.

## Recorded development checks

The real Qt Quick greeter and real Weston process were killed separately in a
disposable VM. Both were replaced by new working password screens, followed by
incorrect-password rejection and successful native login. Normal completion still
returned success. Real package removal restored the original helper bytes, mode
and diversion list; reinstall did not restart the active display manager. Headless
Weston child-process tests cover successful greeter exit, nonzero exit, missing
greeter executable, unexpected clean compositor exit and missing compositor.
These are process-supervision checks, not simulated password authentication.

The two-second failure delay limits restart frequency. It is **not a bounded
retry budget**: the unchanged SDDM daemon may retry a permanently failing Wayland
greeter repeatedly. This remains a production acceptance blocker, alongside the
exact-version maintenance constraint. GDM is retained; this experiment must not
be advertised as a complete recovery or security solution.
