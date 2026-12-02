# SaffronCore 2.0.1 verification

This maintenance release was checked in disposable QEMU/KVM guests with four
virtual CPU cores and 6 GiB RAM on an AMD host. UEFI guests use OVMF Secure
Boot. Debian 13, GNOME 48, the kernel and partitioning policy are unchanged.

## Device settings and everyday controls

The installed control center reports 23 panels. The new Home directory covers
all of them with 27 direct entries. Real GTK checks compare the installed panel
inventory, activate every row, check its exact target, and exercise password,
printer, VPN, Wi-Fi, fingerprint, language, privacy, remote-login and default-app
searches. Both `wifi` and `Wi-Fi` work; Enter in Home search opens the filtered
device directory. Empty results and clearing search are tested. Users, printers
and privacy panels were also opened visually. Complete native panels open in
a separate Settings window; Home does not reimplement their hardware services.

Eight GTK suites cover device settings, the login notifier, all Home pages,
700 × 500 layout, selected sidebar rows, integrated update pages, update-state
transitions and the standalone fallback for older desktops. Fixtures exercise
current/newer/empty/error/local/staged states. Checks do not install, preparing
does not immediately restart, cancellation removes the restart action, and
package maintenance remains separate. The packaged instructions are checked
against the package version; every USB/static ZIP file and hash is verified.

The Productivity Bar's Notifications row was clicked in the running desktop.
Nine fixture messages produced the matching count; wheel scrolling moved the
native history, Clear removed the messages and updated the count, and Escape
closed it. A saved update notification was clicked after its emitter exited:
D-Bus activated the notifier, opened the correct Home update page and withdrew
the notice without installing anything. These shell checks used a disposable
read-only probe extension, absent from the delivered image and packages.

A real-shell layout regression checks that desktop cards clear the activity
and notification rows on both sides, with Focus active/inactive and at 100%
and 125% text size. The live-image inspection caught and corrected a spacing
overlap before publication.

The login notifier is unprivileged, skips live sessions and waits 45 seconds.
Its tests cover signed release selection, cached APT simulation, offline
failures, opt-out and Review/Later actions. It never prepares, installs or
restarts updates. Package-list refresh remains the existing APT daily job;
manual Check performs a fresh refresh. Fastfetch shows the actual SaffronCore
version and default logo. The original status symbols and cursor theme ship
with configurable cursor size and an Adwaita fallback.

## In-place update and package integrity

The final 1,296,668-byte updater was fetched from a local HTTPS fixture serving
the signed ordinary text feed. Its SHA-256 is
`d278e2147056dcbfe5ac68da235a143180dc3703ee9c3194a39f86ab9b60bfcb`.
The test starts from the exact installed 2.0.0 reference system. Preparation
succeeds with an unavailable Debian repository and changes only the updater;
it performs no APT index refresh. The actual offline reboot installs all six
2.0.1 packages plus Fastfetch and libyyjson, and returns to password sign-in.

Five personal files, Notes/tasks, ownership and modes, favorites, wallpaper,
widget preferences, account/password state and a modified configuration file
are compared before and after. The existing GRUB menu, EFI-file hashes and
persistent UEFI Boot-variable hashes are compared too. Results are attached as
`ota-result.json`. The completed update must report success, reject replay and
leave a clean package database. A simulated next-version updater must change
only the updater while retaining Home and the desktop.

The updater contains both pinned Debian dependencies for offline installation;
an equal or newer installed dependency is retained. Component checks reject
missing/changed files, symlinks, FIFOs, traversal and incomplete manifests.
Package ownership is disjoint. Extracted package source and embedded payloads
match the final source tree. Stable sequence **2026120103** and Testing sequence
**2026120104** offer identical bytes; catalog sequence is **2026120104**.
Both 2.0.0 entries are withdrawn. The updater uses HTTPS files, not GitHub APIs.

## Image, installation and publication

The final 2,135,228,416-byte ISO passed every embedded checksum. Its SHA-256 is
`897e91bcf7e167df298bc99d57e67b129f801b4c6d1b5ebfdecafdbd74d0e76b`.
The audited filesystem and package manifest match the image. It boots as raw
USB with UEFI Secure Boot and as a CD-ROM with legacy BIOS; both live sessions
pass the identity, package, extension, service, permission and media checks.

Calamares completed a fresh erase-disk installation on a blank 40 GiB virtual
disk with unencrypted ext4. With the ISO disconnected, the installed system
booted from disk and accepted the chosen password. Secure Boot remained enabled;
root is locked, passwordless sudo and automatic login are absent, and the live
account and installer packages were removed. All six SaffronCore packages are
2.0.1, Fastfetch is present and package dependencies are clean. The installer's
before/after persistent Boot-variable and protected EFI-file records match.

The image has 1,636 packages: six SaffronCore packages and 1,630 upstream binary
versions. Existing public source archives cover the base; the additional
source archive contains the exact Fastfetch and yyjson source packages. The
root filesystem audit checks clean package state, empty home directories and
machine IDs, locked preconfigured accounts, no network credentials or SSH
host private keys, and no extracted b43/b43legacy blobs. It also checks the
finished boot policy and installation-specific loader identity handling.

The publication scan covers source plus unpacked packages and ZIPs. Only two
deliberate credential-URL rejection fixtures at reserved example domains are
allowed. The signing private key remains outside the source and artifacts.
Release files have a signed SHA256SUMS and build provenance. Uploaded asset
sizes and hashes are compared before publication, with anonymous feed and full
download checks recorded afterward. This is a focused review, not a complete
vulnerability audit or a promise that every bug has been found.

Physical Acer firmware, real Wi-Fi, suspend, touch hardware, fingerprint
readers, encrypted installations and arbitrary dual-boot layouts are outside
this release's VM coverage. Earlier alongside-OS and shim-maintenance results
are historical evidence in the [1.4.0 record](VERIFICATION-1.4.0.md). Earlier
performance figures are in the [2.0.0 record](VERIFICATION-2.0.0.md); this patch
makes no new measured speedup claim. See the [release acceptance process](PUBLIC-RELEASE.md#release-acceptance)
and [risk notice](../RISK-NOTICE.txt).
