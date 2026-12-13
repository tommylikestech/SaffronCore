# SaffronCore 2.1.0 Stable verification

## December 13, 2026 promotion

The existing six packages and ISO were promoted without rebuilding them. The
original Ed25519 manifest and publication receipt verified. All 52 original
GitHub asset digests and sizes matched the local files. The Stable USB guide
was refreshed around the same updater. The original installer and About
screen retain the build label Testing. The update preference is separate.

A fresh disposable copy of an installed 2.0.1 machine downloaded 2.1.0 from
a locally hosted signed Stable feed, prepared, cancelled, prepared again
and performed a real offline restart. The saved user password opened the
desktop. Five personal files including Notes and Tasks matched byte for byte,
as did ownership, modes, account credentials, favorites, wallpaper, font,
widget preference and edited configuration. The boot menu, EFI files and
persistent boot variables matched. Secure Boot and integrity lockdown stayed
enabled. Package checks, the running desktop and rejection of a replay passed.
The first automated login timed out at the password prompt during startup.
Entering the existing password when the prompt was ready succeeded.

The following dated report covers the unchanged installation image, original
Testing release and earlier workflow checks. Its channel labels are historical.

## SaffronCore 2.1.0 Testing verification

Current checks: 3 December 2026 local time (4 December UTC), disposable
QEMU/KVM guests on an AMD host, four virtual CPU cores and 6 GiB RAM.
UEFI tests use OVMF Secure Boot. Stable remains 2.0.1. Historical Alpha 1
results are recorded separately and are not substituted for these checks.

## Frozen artifacts

- Complete updater: `saffroncore-recovery-update_2.1.0_all.deb`, 1,302,994 bytes;
  SHA-256 `213ebe107dba059bc7a1f64480fb805248b3fa94c3f1ce81f16738b5c3367eef`.
- ISO: `saffroncore-2.1.0-amd64.iso`, 2,137,325,568 bytes;
  SHA-256 `ae386f931434736e41a92fa9f65ec6f3de8f7c78f8b29e19b38a8192c5f53a0f`.
- All six product packages use 2.1.0. USB and static-site ZIP checks compare
  every file and checksum, the embedded guide, installer script and version.

## In-place upgrades

The installed 2.0.1 client downloaded the exact updater from a disposable
HTTPS server serving the signed text catalog, sequence 2026120301. System-only
preparation succeeded with a deliberately unavailable APT repository, without
refreshing package indexes or changing other package versions. Preparation,
cancellation, preparation again and the actual offline restart were exercised.

Afterward, five personal files, Notes/tasks, ownership and modes, favorites,
wallpaper, font and widget preferences, account/password records and an edited
configuration matched their baseline. GRUB menu bytes, all EFI file hashes and
persistent Boot-variable hashes were unchanged. Secure Boot remained enabled.
The updater reported completion, rejected replay and left a clean package
database. A simulated future updater retained the installed desktop and Home.

A separate clone of Internal Alpha 1 completed the local updater's
prepare/cancel/restart path with the same data and boot comparisons. Its
existing credentials were retained. A disposable legacy-marker fixture also
verified that the actual new launcher opens the standalone updater while old
alpha Home would intercept the normal update pages. The marker is removed by
the real core upgrade. Existing password-free alpha accounts are not silently
locked or assigned invented credentials; their owners must choose a password.

## Passwords and desktop paths

The shipped account dialogs reject empty, three-character and mismatched
passwords before creating accounts or changing credentials. Cancelling native
administrator authentication creates no account. Approving it creates a
password-protected standard account without administrator groups. That account
also reached its desktop through a real four-character GDM login, and
passwordless sudo was denied. Root remains locked. A native authenticated
password change to four characters passed
lock-screen unlock and GDM sign-in. Yescrypt remains in use; 32 concurrent
four-character hashes were individually verified against libcrypt.

Real GTK suites cover all 23 native device panels with 27 direct entries,
search and no-results recovery, Home navigation, all thirteen pages at 700 px,
new settings bindings and both update pages. Deterministic backend fixtures
exercise no-update, newer, local, staged and failure states; those fixture
checks supplement the real upgrade rather than replacing it. A saved native
update notification was clicked after its emitter exited: D-Bus activated the
notifier, opened Home and withdrew the message without installing or restarting.

The actual Shell passed orb hover at left/center/right, Super+B and Escape,
opacity, reduced motion, app auto-hide, always-on mode, overview, fullscreen
and disabled states. A real MPRIS provider exercised artwork replacement,
play/pause, next and previous. HTTPS artwork, supported redirects and opt-out
worked; credential URLs, unsafe schemes/redirects, SVG, oversized data and FIFOs
were rejected. Notifications arrived and retreated, and history opened.
Glass and Minimal lock styles, clock size, date, greeting, 12-hour time,
incorrect-password rejection and successful unlock were checked.

All 256 visibility-policy combinations passed. Disabling and re-enabling the
extension succeeded. A boot-wide log scan caught a native Xwayland-exited
diagnostic from the GDM greeter (UID 112) during transition to the user session.
It is retained in the evidence; the current Wayland user session has no
JavaScript errors. This is not a claim that all sessions are error-free.

## ISO and release-content checks

The exact ISO booted as USB media under UEFI Secure Boot and as a legacy BIOS
CD. Both reached the live desktop, passed every embedded media checksum,
reported 2.1.0 Testing in Fastfetch and passed service/extension checks.

The exact ISO completed a fresh Calamares installation onto a blank 40 GiB
virtual disk using unencrypted ext4. The installer visibly rejected a
three-character password and accepted four. After powering off and removing
the virtual installation media, the installed system booted with Secure Boot
enabled and accepted the four-character password at GDM. Desktop/services,
all component versions, native administrator separation and dependencies passed.
The live account/installer were removed, root stayed locked, and saved installer
evidence confirms persistent boot variables and protected EFI files were
preserved. This is a fresh single-OS VM installation, not a new dual-boot test.

The final filesystem contains 1,636 installed packages. Every one of the 1,630
upstream binary versions is covered by the source mapping and published source
archives. The 2.0.1 base ISO hash was verified before rebuilding. The audited
squashfs, initramfs and package manifest match the final ISO. Intel and AMD
early microcode and font/icon copyright notices are present. Excluded firmware
remains absent. Home directories and machine IDs are empty; preconfigured
passwords are locked, and network credentials, host SSH private keys and random
seeds are absent. `dpkg --audit` is clean.

590 packaged files were inspected, including nested components and pinned
dependencies, with 478 direct package/source comparisons. No private key,
token or QA-only probe/account content was found in the packages. Source and
release archives were scanned separately; the only credential-URL matches
were documented rejection fixtures at reserved example domains.

## Limits and publication

Physical Acer firmware, Spotify itself, multiple physical monitors, encrypted
installations and new dual-boot installs were not tested for 2.1.0. Existing
boot-policy tests and prior dual-boot evidence remain historical. Media tests
used an MPRIS provider; unsupported artwork falls back to an icon. No RAM,
performance, OLED burn-in or universal hardware guarantee is made. VM results
do not certify physical firmware safety.

Testing requires explicit opt-in. Changing back to Stable does not downgrade
2.1; restore a full backup to roll back. Four characters meet the requested
minimum but longer unique passphrases provide better protection. Native
administrator checks remain. The updater does not flash firmware, change boot
priority, reset passwords or automatically install/restart at sign-in.

Publication checks are recorded separately in `PUBLICATION.json` after upload.
Compare signed `SHA256SUMS` and that public-download record accompanying the
release. These artifact tests alone do not assert publication is complete. The updater uses
ordinary signed HTTPS files, not GitHub's API; normal hosting limits apply.
