# SaffronCore native sign-in — development

Alpha15 evaluates an original SaffronCore Qt Quick theme using Debian's SDDM
authentication/session backend. It preserves the existing logo, Orbit wallpaper,
Inter typography, warm accent and translucent clock card. The lock screen remains
the separately tested PAM/Wayland lock; a greeter is not a session locker.

## Installation boundary

`saffroncore-greeter-theme` installs presentation files and an example configuration.
It has no maintainer scripts, replaces no PAM file and does not select a display
manager. GDM/GNOME remain installed. SDDM itself is a Debian dependency with its
own maintainer scripts: its post-installation step rewrites the display-manager
symlink to the alias named by `/etc/X11/default-display-manager`. A disposable-VM
dependency test retained GDM but changed its equivalent alias; QA restored the
exact original symlink. This is recorded rather than called an untouched setup.

The example uses an unprivileged Wayland greeter with Weston's kiosk shell. Weston
runs only for the sign-in screen; the logged-in SaffronCore desktop uses Wayfire.
Debian's SDDM manual labels Wayland greeter support experimental. This example is
not automatically enabled and is not a production migration instruction.

## Authentication and interaction

The theme passes the selected account, entered password and selected session to
SDDM's documented login method. It does not invoke a shell, authenticate passwords,
persist credentials or alter PAM. The visible password field clears after each
submission and after failure/success. Repeated submissions are disabled while
SDDM handles authentication; its real result drives feedback. Password masking
is not a promise of secure memory erasure in the Qt runtime. Established SDDM/PAM
remain responsible for credential handling and administrator policy.

Account/session models come from SDDM, including an explicit username path for
accounts outside the visible list. A remembered session is respected; first use
prefers the native session if available. Power actions require a second explicit
confirmation and warn about other signed-in users. The clock updates at minute
boundaries. There are no required animations or remote resource requests. Names
and errors render as plain text; display-name markup cannot become executable UI.

The wallpaper comes from administrator-owned theme configuration. The greeter
does not read a selected user's Home preferences or private files before login.
Per-user lock-screen customization continues in Home after authentication.

## Known compatibility gates

**Alpha15 fails the greeter-crash recovery gate.** Killing the real Wayland
greeter in the disposable VM left SDDM running without a replacement password
screen. The unprivileged Wayland helper reported a successful exit despite the
child crash. Restarting SDDM recovered it, but unattended recovery is required
before replacing GDM. The later compositor-crash test was not reached. GDM was
restored as the default after the experiment; do not enable this example as a
production login manager. A focused helper fix is a separate development stage.

Alpha16 supplies that optional experiment in `saffroncore-greeter-recovery`.
Real greeter and compositor SIGKILL recovery now pass in the VM, with subsequent
password login. It remains development-only: repeated permanent failure, input
and accessibility coverage, hardware and final migration are still open. The
theme does not require or activate the experimental helper. See
[the separate recovery boundary](NATIVE-GREETER-RECOVERY.md).

The pinned SDDM Wayland keyboard backend reports keyboard controls unavailable.
The theme only exposes Caps Lock/layout controls when the backend actually
supports them. Non-US layouts, input methods, on-screen keyboard, screen readers,
arbitrary MFA/PAM conversations, user switching, multiple monitors, physical
suspend and graphics-driver coverage require their own real acceptance tests.
No PIN, fingerprint or face authentication is implemented by this theme.

Keep GDM available until real failed/successful password login, session selection,
logout, keyring, polkit, portals, locking, service cleanup, restart and fallback
are verified. A QML preview alone is not authentication or migration acceptance.
Final ISO installation and signed in-place migration remain separate gates.

## Provenance

The QML/theme is original SaffronCore GPL-3.0-or-later code. Branding/artwork and
Inter retain their existing notices. The theme itself leaves Debian's SDDM,
Weston and Qt code unchanged. Alpha16's separate optional recovery package
modifies only the unprivileged launcher, as documented in its own boundary.
All retain their licenses/corresponding-source obligations. No third-party
theme artwork or authentication frontend is copied into this theme package.

Alpha16 uses a steady focus caret in the two input fields. Repeated software-VM
observations found that the blinking caret caused continuous redraws; a steady
delegate preserves editing/focus while avoiding those frames. This is a measured
sign-in-path change, not a whole-desktop, hardware or battery performance claim.

References reviewed: [SDDM theming API](https://github.com/sddm/sddm/wiki/Theming),
[Debian 13 configuration manual](https://manpages.debian.org/trixie/sddm/sddm.conf.5.en.html),
and Debian SDDM `0.21.0+git20250502.4fe234b-2` source/package scripts. Source inspection
is not a security audit or a claim that the backend has no vulnerabilities.
