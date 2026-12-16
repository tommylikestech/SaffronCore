# SaffronCore 2.2 Beta 3 development check

15 December 2026 · x86-64 · Debian 13 · `2.2.0~beta3`

This is a local in-place test kit for Beta 2. Stable remains 2.1.0 and the
published Testing channel remains Beta 2. Read the [security guide](SECURITY.md)
before opting in. Back up and use a disposable VM or a restorable test PC.
Extract the entire ZIP, read START-HERE.txt and run `bash INSTALL-USB.sh`.
In Home → SaffronCore updates, check, prepare, save work and choose Restart
& install. A separate ISO boot is unnecessary.

| Tested file | SHA-256 |
| --- | --- |
| SaffronCore-2.2.0-beta3-USB.zip | `6591d918445aa97942445de509c1b75eb2fa9f90c4ec7b4c20bbac5391729666` |
| saffroncore-recovery-update_2.2.0~beta3_all.deb | `8d5a72d236fe9a7f798cb2d506ac40c09ac365d059f72b18aeb3308cf4e2c88b` |
| saffroncore-home_2.2.0~beta3_all.deb | `9f33623116e90152e80cc2c8cd3da1e270e46f054606dd24393a74fecef60b6d` |

## Final kit

- Verified all eight checksums and guides inside the nine-file ZIP, signed the
  outer checksum and verified the signature using the existing public key.
  Reused the unchanged Beta 2 compiled Wayfire, lock screen and greeter recovery
  binaries, checked their source directories and repackaged them for Beta 3.
  The other components were built from source. Package ownership, identity
  and rejection of unsafe or damaged payloads passed.
- A second QEMU Secure Boot guest upgraded from the public Beta 2 with the
  final kit. Ran the USB installer, prepare, cancel and prepare again,
  restarted through the offline update, signed in and inspected Home.
  Compared five files including Notes and tasks, owner, permissions, pins,
  wallpaper, settings, account and password state, edited configuration,
  EFI file hashes, GRUB menu and persistent boot variables. All matched.
  APT, dpkg and the 12 installed SaffronCore package versions passed.
  No failed system units. File Check was disabled and inactive and all three
  optional runtimes were absent. Native power, MIME handlers, search and
  backlight selection tests passed. The VM logged EGL fallback and GTK label
  measurement warnings.
- Wayfire and SDDM were active. GNOME Shell, Mutter, GNOME Settings, GDM,
  and the GNOME session were absent as installed packages. Archived 20
  unmodified configuration files from retired components. Some dpkg records,
  local configuration, Keyring, applications and libraries remain. The GNOME
  desktop environment has been removed.

## Optional tools on the first guest

The first QEMU guest tested an earlier kit, then installed the exact final
Home package for focused retests. The first installation of FreshClam exposed
two competing updater jobs. Reinstalled with the revised helper and checked
the daily timer, no resident updater, real signatures and no failed units.

- Turned monitoring on in Home. Tested the actual scanner isolation, review,
  Keep anyway, permanent deletion and disabling. Repeated a three-file batch
  with the final Home package. Two ordinary files, including a renamed partial
  download, returned intact. A harmless EICAR test file remained held. The
  batch took 5.71 seconds, with the service cgroup around 15 MiB idle and
  973 MiB peak. This is one VM observation. No whole-desktop speedup is claimed.
  Regression tests also exercised collisions, unavailable definitions, stale
  decisions and files changed during scanning.
- Created and locked a Vault from Home. Verified a real encrypted file
  round trip, a wrong passphrase rejection and a non-executable FUSE mount.
  The 15-minute idle interval was not timed.
- Installed Vanilla Waydroid in the first guest. Verified the private bridge
  received a DHCP lease and resolved and reached deb.debian.org with the
  firewall enabled. Tested software graphics repair through polkit, a signed
  APK via Files' GIO association and rejected a damaged APK. Checked the
  foreground activity and absence of Google Play, GSF and GMS package IDs.
  With the final Home package, retested cold startup, verification and
  same-ID installation. The Android activity reached the foreground. The
  installer deliberately reports an existing package without claiming a
  version upgrade. Simulated delayed probes also passed.

## Coverage limits

No new ISO, fresh installation, public OTA or public release was attempted.
The current USB tests used the updater commands for prepare and cancel.
The recovery script, rollout acceptance suite and full graphical flow must
be rechecked before distribution. The checks cannot certify a physical Acer,
dual boot, every browser download behavior, every APK or every GPU.
No live malware was used. No independent security review has been performed.
