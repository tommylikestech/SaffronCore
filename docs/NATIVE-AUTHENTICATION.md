# Native authentication — development

Alpha21 is local development. This document describes the implementation under
test, not release acceptance. GNOME/GDM remain the tested fallback. No password,
PAM policy, firmware, EFI file or boot priority is changed by the locker package.

## Lock-screen boundary

The SaffronCore lock-screen package builds pinned Swaylock 1.8.2 with an original
Cairo/Pango presentation layer. The existing SaffronCore logo and wallpaper are
retained. Clock, personal greeting, password prompt and feedback share the
desktop's typography and warm accent. Glass is a translucent card, not a live
blur of private windows. The clock wakes once per minute; input causes redraws.

Swaylock continues to own the password buffer, PAM helper process, keyboard
input and ext-session-lock protocol. The presentation only reads password
display length to draw dots. It never reads, records or authenticates the secret. The
package requires Debian's swaylock package for its administrator-managed PAM
service; it does not replace that file or install a setuid program. Authentication
continues through PAM, including the administrator's configured failure policy.

A session-scoped systemd user service owns the foreground locker. It announces
readiness only after Swaylock receives the compositor's locked acknowledgement.
The lock command waits for this acknowledgement and concurrent requests share
one unit. Crash retries are bounded; the compositor remains locked between
attempts. The service stops with the native session and never starts at login
unless locking is requested. Core dumps are disabled for the locker. Home's
settings loader execs the C binary, leaving no extra Python process resident.

The small integration patch requires a successful PAM reply before sending the
explicit Wayland unlock request. A signal or failed display loop cannot take
that success path. The compositor's existing fail-closed lock protection stays
enabled. A replacement lock client can recover a crashed locker while keeping
the session protected. These paths need real installed-session tests.

Custom images are bounded local regular PNG/JPEG files. Symlinks, special files,
oversize files and unsupported formats fall back to the shipped wallpaper.
Only fixed, shipped branding assets may use SVG. No remote resource is fetched.
Clock and greeting preferences reuse Home's existing schema rather than create
a separate settings app. The user's display name is rendered as plain text.

If the branded locker repeatedly crashes, its bounded retry limit starts a
recovery password screen using Swaylock's original Cairo indicator. This path
does not decode a wallpaper, load Home preferences or run the Pango presentation.
It retains the same PAM helper, authenticated-unlock gate and compositor lock.
The original renderer only adds a fixed password/recovery instruction. A normal
successful unlock does not restart either locker. A failure in the shared
authentication/compositor infrastructure can still prevent recovery; the system
must remain protected instead of exposing the desktop.

## Source and compatibility

The package includes the pinned MIT upstream archive, license, identity and
checksum; the exact applied patch; the original SaffronCore presentation sources
and GPL license; and the packaging script. Upstream PAM, password-buffer handling
and credential transport remain unchanged. Alpha21 adds display-only metadata
alongside the existing input operations: append increments a codepoint count,
Backspace decrements it, and all existing clears reset it. The byte count still
controls buffer capacity and authentication transport. Presentation reads only
this metadata, never the secret buffer. The count describes Unicode codepoints,
not multi-codepoint grapheme clusters, and remains visually capped at twelve dots.
The build exercises the actual patched input code under address/undefined-behavior
sanitizers for UTF-8, deletion, full-buffer rejection and clearing. The test binary
is not installed; its source is included for reproducibility.
The build requires Debian 13 amd64 dependencies and enables PAM
explicitly. Upstream and Debian package versions are distinct identities.

Debian 1.8.2-1's [patch series](https://sources.debian.org/src/swaylock/1.8.2-1/debian/patches/)
contains a man-page formatting fix and a zsh completion install-path change;
neither changes the authentication core. This package installs neither generated
man pages nor shell completions. The binary uses stack protection, fortified
calls, PIE, full RELRO and a non-executable stack; build success alone does not
establish runtime security.

This remains a keyboard-password locker. Screen-reader/on-screen-keyboard
integration, arbitrary multi-factor PAM conversations, PIN authentication and
physical suspend/hotplug acceptance are not established by this implementation.
No fingerprint or face authentication is introduced. The initial login greeter
is a separate security boundary and remains GDM until a replacement is tested.

Before retiring GNOME, complete the native Home, application, accessibility,
login lifecycle, migration and final ISO/OTA gates in NATIVE-GNOME-RETIREMENT.md.
