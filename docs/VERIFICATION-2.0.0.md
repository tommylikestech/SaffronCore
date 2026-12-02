# SaffronCore 2.0.0 verification

Tests use disposable QEMU/KVM guests on an AMD host, with four virtual CPU
cores and 6 GiB RAM. The base is Debian 13 and GNOME Shell 48; UEFI tests use
OVMF Secure Boot. This release changes SaffronCore packages, not the kernel
or partitioning/bootloader implementation.

## Home, Settings and updates

- Real GTK checks exercise all thirteen lazy pages, local settings search,
  no-results recovery, navigation and typed preference writes. At 700 × 500,
  every page fits and the collapsed sidebar remains reachable.
- SaffronCore and Debian package updates share Home's window and navigation.
  Tests with deterministic backend fixtures verify that checking does not
  install, preparing does not immediately restart, cancellation hides the
  restart action, failures are visible and package maintenance is separate.
  A busy operation prevents accidental window closure. A 101-package fixture
  creates 50 rows initially and reveals the remaining rows on request.
- The standalone updater fallback hosts both pages for older desktops before
  Home is upgraded. The main Settings desktop entry is preserved by a package
  diversion; removing desktop integration in a disposable live guest restores
  the original entry byte-for-byte. The normal Settings entry opens Home.
- Native advanced device panels remain installed. This is not a rewrite of
  every GNOME hardware settings panel; network, display and device-specific
  options continue to use the existing system services and panels.
- A real package check from the freshly installed Home page requested native
  administrator authentication, refreshed the configured Debian lists and
  displayed the current state with no Install action when no upgrades existed.

## Shell, authentication and motion

- Real libinput touchpad events enter and leave Spaces. A second upward swipe
  stays in Spaces. Native search works, Your apps opens SaffronCore's library,
  horizontal gestures change its pages and only one shelf is visible.
- The control center fits 1280 × 800, 1024 × 768 and 1920 × 1080 at 200%.
  Focus and widget controls track actual preferences; the settings button
  opens Home. Native wired-network and power submenus remain functional.
  Disabling/re-enabling the extension restores native search parenting and
  recreates SaffronCore's surfaces.
- Sign-in and native Polkit prompts were inspected with the SaffronCore logo,
  requested action and account visible. A wrong test password was rejected;
  the correct test password was accepted. Branding does not read passwords or
  replace authentication. Third-party app dialogs can have their own design.
- Notification animation tests sample arrival and retreat, all three bar
  positions, replacement, reduced motion, native fallback and extension
  lifecycle. Do Not Disturb and Focus retain native suppression. The expiry
  fixture supplies pointer activity because GNOME keeps banners while idle.
  Software-rendered QEMU needs a separate test-only extension to exercise
  animations; it is absent from shipped packages and images.

## Resource measurements

Home creates the selected page lazily and loads a bounded 420 × 292 wallpaper
thumbnail on one background worker. Image dimensions and file size are bounded;
stale thumbnail results are discarded. The desktop clock follows clock events.
There is no new resident service or web runtime for Home or update pages.

Three interleaved runs in the same upgraded VM compare the 1.4.1 and final
2.0.0 Home code. Median construction time, including Python imports, was
1,007.11 ms versus 1,056.59 ms; PSS was 127.88 versus 131.37 MiB, and RSS was
208.31 versus 212.04 MiB. Both initially materialized one page. The richer
overview uses 306 widgets versus 204. These are application construction and
memory measurements, not first-frame timing or an OS-wide speedup claim.
The additional Home features cost about 3.5 MiB PSS in this fixture.

## Signed in-place update

A fresh overlay of the exact installed 1.4.1 reference system downloaded the
final signed 616,246-byte updater from a local HTTPS text-feed fixture. The
system-only preparation test deliberately configured an unavailable Debian
repository and still prepared successfully, without an APT index refresh or
any other package-version change. The actual offline reboot installed all
six 2.0.0 packages and returned to password sign-in with a clean package database.

Five personal files were retained byte-for-byte, including Notes/tasks and
editor settings. Ownership, modes, favorites, wallpaper, widget preference,
the account/password hash and a modified configuration file were preserved.
The existing GRUB menu, all EFI-file hashes and persistent UEFI Boot-variable
hashes were unchanged; Secure Boot remained enabled. The completed update was
reported correctly and replay was rejected. The Home integration suite passed
against installed 2.0.0 code, including fully visible selected sidebar rows.
The final dependency correction leaves those application source bytes unchanged.
USB archive checks verify the complete file set and every hash;
the USB route uses the same verified updater payload.

A simulated next-version updater package produces an APT plan that changes
only the updater, keeps Home and the desktop installed, and leaves dependency
checks clean. This guards the required preparation step for future releases;
Home's updater dependency is a compatible minimum, not an exact-version pin.

Every component is checked for identity, version, architecture and SHA-256.
Host tests reject missing or changed payloads, symlinks, FIFOs, path traversal
and incomplete manifests. Package ownership is disjoint, exact dependencies
are aligned, and packaged source bytes match the source tree. The signed
catalog uses sequence **2026120102**, with Stable entry **2026120101** and
Testing entry **2026120102**. It uses ordinary HTTPS files, not an API.

## Image, installation and publication

The final 2,135,228,416-byte ISO passed every embedded checksum. Its SHA-256 is
`a67fa89c9784cbae2d1f34576e03a62ea6b38bc46666c2353e0b5128e23c11bb`.
The audited root filesystem and package manifest match the image. The exact
ISO booted to the live desktop both as raw USB with UEFI Secure Boot and as a
CD-ROM with legacy BIOS. Both live sessions passed identity, package, extension,
service, permission, compressed-swap and embedded-media checks.

Calamares completed a fresh erase-disk installation onto a blank 40 GiB
virtual disk with unencrypted ext4. With the ISO disconnected, the system
booted from disk and accepted the chosen account password. Secure Boot stayed
enabled; the root account is locked, automatic login and passwordless sudo
are absent, and the live account and installer packages were removed. All six
SaffronCore packages are 2.0.0 and APT dependency checks pass. The installer's
before/after persistent Boot-variable and protected EFI-file records match.

The image includes 1,634 packages: six SaffronCore packages and 1,628 upstream
binary versions covered by the existing public corresponding-source archives.
Both Intel and AMD microcode are present. Package auditing is clean; the image
has empty home directories and machine IDs, locked preconfigured accounts and
no network credentials, SSH host private keys or extracted b43/b43legacy blobs.
Finished GRUB defaults retain the installation-specific loader identity.

The source/artifact review scans unignored source and recursively inspects
packages and ZIPs for credential patterns. The only matches are two deliberate
credential-URL rejection fixtures using reserved example domains. The signing
private key stays outside the repository and delivered files. Release assets
have an Ed25519-signed `SHA256SUMS` and input/output provenance; GitHub asset
sizes and digests are checked against those local files before publication.
An anonymous feed and full-download verification record is attached after
publication. This is a focused review, not a comprehensive vulnerability audit.

Physical Acer firmware, real touch hardware, Wi-Fi, suspend, fingerprint readers,
encrypted-installation variants and every dual-boot layout are outside this
release's VM coverage. The unchanged installer policy's earlier alongside-OS
and shim-update tests remain in the [1.4.0 record](VERIFICATION-1.4.0.md).
They are historical evidence, not a new 2.0.0 dual-boot test. No universal
hardware, performance, legal or security guarantee is claimed.
