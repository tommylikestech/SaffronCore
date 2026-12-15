# SaffronCore 2.2 Beta 2 verification

14 December 2026 · Testing · x86-64 · Debian 13 · `2.2.0~beta2`

[Download the prerelease](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0-beta.2) · [Upgrade guide](BETA-2.2.0-beta2.md) · [Corresponding sources](CORRESPONDING-SOURCE.md)

**Back up first.** This beta replaces the GNOME desktop and GDM on 2.1.0.
Stay on [2.1.0 Stable](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.1.0)
to keep that session. Returning to the Stable channel cannot roll back the migration.

## Tested files

| File | SHA-256 |
| --- | --- |
| SaffronCore-2.2.0-beta2-x86_64.iso | `bb067fe78c41dbc55f4e071bfda30122c39ecb7a36f0c1cafd0c01d2bab8baa9` |
| SaffronCore-2.2.0-beta2-USB.zip | `32d3c44f3d71434f42e6eb55f4010dc3d0aff36fcfcf2460da1a2986113beee1` |
| saffroncore-recovery-update_2.2.0-beta2_all.deb | `7a4eac358b5f414a38897e166715b9b5fef538038dd5dba4da8a9cd39b12aa4c` |

## Power controls

- Opened the rightmost Shelf power menu and Control Center with Super+S.
  Both offer Restart and Shut Down. Dismissing the confirmation left the
  desktop running. A regression check covered Cancel as the default and close
  response, a pending-update warning, unknown actions and duplicate requests.
- On an upgraded VM, a test application held a real logind shutdown inhibitor.
  Confirming Restart showed the blocking application's reason and the boot ID
  stayed the same. After releasing the inhibitor, a confirmed Shelf restart
  reached sign-in with a new boot ID. Signed back in, confirmed Shut Down in
  Control Center and verified that the guest exited. The live legacy BIOS VM
  also powered off after the live-media prompt.

## Upgrades and desktop

- The installed updaters on separate 2.1.0 and Beta 1 QEMU systems downloaded
  the signed Testing catalog (sequence 2026121401) and recovery package from a
  disposable HTTPS server. Both completed prepare, cancel, prepare again and
  offline restart. A deliberately unavailable Debian source did not prevent
  system-only preparation. A replay was rejected. The simulated next updater
  changed only the updater package.
- Both migrations passed password sign-in, APT checks, GRUB menu and EFI file
  comparisons and persistent boot-variable comparisons. Secure Boot stayed
  enabled. All five sample files retained their bytes, ownership and modes.
  The checks included Notes and tasks, wallpaper, pins, widget preferences,
  account and password state and edited configuration.
- In another 2.1 VM, extracted the final USB ZIP, ran its installer, opened
  Home, checked for updates, prepared, cancelled and prepared again. Chose
  Restart & install, authenticated, waited for the offline update and signed
  in. The boot comparisons and APT checks passed. Inspected the enclosed guides
  and verified the eight checksums inside the ZIP against the files.
- Home showed its 13 pages at 700 pixels wide. Navigation, search, empty
  results and 12 native device dialogs passed. Exercised app defaults,
  accessibility settings, keyboard preferences, display preview and rollback,
  volume, mute and audio service recovery, wired disconnect/reconnect and
  appearance. Confirmed default APK and Debian handlers and rejection of
  invalid APK data without enabling Android.
- Tested Focus, activity validation, notification ownership, bounded decoding,
  two notification actions and dismissal. Home's read-only online check
  offered no install or restart for the current version. Controlled tests
  covered slow and failed checks, updater states and notification actions.

## Installation and image review

The rebuilt ISO booted into the native desktop under both legacy BIOS and
UEFI Secure Boot. Each guest checked the embedded media checksums. Installed
with Calamares on a blank 40 GiB virtual disk using UEFI Secure Boot. The
installer rejected three characters and accepted four. Booted the installed
disk without the ISO. An incorrect password failed and the correct password
opened the desktop. The installer records matched for persistent boot variables
and unrelated EFI files. The 12 installed package identities, native runtime
hashes, native-only package checks, Flatpak remote, kernel lockdown and package
database passed. No failed system units were reported on the fresh installation.

The strict image audit mapped all upstream versions in the 1,412-package image
and scanned 879 configuration files without finding matching credential
patterns. Compared the package manifest against Beta 1. The upstream versions
were unchanged. Verified the hashes of the supplementary source archives
against the prior signed manifest. These checks provide limited evidence,
not comprehensive security certification.

## Limits

The 13 December private builds used the same version number but different
bytes. Their emulated panel and battery tests and full Android provisioning,
APK launch and .deb double-click tests are historical. This release did not
repeat all of those hardware and runtime tests. The optional Android images
are separate downloads. PCs running a private Beta 2 already have this
version number and will not receive it as a newer OTA.

Physical Acer firmware and brightness keys, dual boot, encrypted installs,
real batteries, Wi-Fi, Bluetooth pairing, multi-monitor configurations and
suspend remain unverified on these files. A dedicated printer panel, Night
Light and external monitor DDC/CI brightness are absent. Some virtual GPU
runs reported EGL fallback warnings. The test harness also saw GTK label
measurement warnings. No performance improvement is claimed.
