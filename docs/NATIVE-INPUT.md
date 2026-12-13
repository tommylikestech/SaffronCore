# Native mouse and touchpad preferences

Alpha18 adds Mouse & touchpad to the existing SaffronCore Home.
It reads and writes the existing desktop peripheral GSettings schemas, preserving
saved preferences and the GNOME fallback. Opening the page does not reset them.
Home remains the settings application; no additional settings daemon is added.

The session translates preferences into its private Wayfire configuration.
Changes in one main-loop turn share an atomic configuration write. The template
is held for one compositor lifetime, so new plugins take effect at the next
login. A module loaded into an older session without metadata disables itself
instead of aborting the compositor. Wayfire
applies speed, acceleration, scrolling, tapping, click method and typing
suppression. The original `saffroncore-input` module applies independent touchpad
handedness, tap dragging, tap button order, middle emulation and send-events
policy through libinput's public configuration API after configuration reloads
and device hotplug. It has no per-frame callback or polling timer.

`saffroncore/input-state` is a read-only method on the existing private session
socket. It reports at most 64 devices and current libinput configuration, without
input events. Home requests it on opening, Refresh and coalesced preference
changes. Device names are bounded plain text. Home disables edits if the native
bridge cannot be read and exposes failures without pretending settings applied.
The local test area observes only clicks and scrolling inside that widget.

Touchpad Off is reversible from the keyboard: Super+I opens Home. The user can
select On again. Off when a mouse is connected uses libinput's device policy.
Hardware may not support every preference; physical touchpad testing, including
external-mouse detection, is required before a release. This page does not
implement gestures, replace libinput, capture global input or alter PAM.

## Verification status

This is a local development checkpoint. Actual package, UI, virtual input,
hotplug, upgrade regression and preservation checks are recorded in
VERIFICATION-2.2.0-native.md. It has not passed public-release acceptance.
Virtual devices exercise the kernel/udev/libinput path, but do not certify an
Acer touchpad or other physical devices. No performance improvement is claimed.

## Source and rollback

The new module, metadata and build recipe are included in the
`saffroncore-wayfire-security` package's source documentation under the existing
GPL-3.0-or-later license. The package name is retained for upgrade compatibility;
the module also handles non-security session integration. Debian supplies
libinput. Its applicable source and notice coverage must enter the next public
image audit. QA virtual-device tools are not runtime package dependencies.

GNOME remains installed and available. The private native configuration does
not overwrite a user's Wayfire configuration. This is not a public update or
an authorization to remove the fallback session.
