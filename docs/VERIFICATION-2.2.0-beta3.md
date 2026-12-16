# SaffronCore 2.2 Beta 3 verification

15 December 2026 · Testing · x86-64 · Debian 13 · `2.2.0~beta3`

[Final beta](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0-beta.3) · [Upgrade guide](BETA-2.2.0-beta3.md) · [Corresponding sources](CORRESPONDING-SOURCE.md)

**Make a full restorable backup first.** Moving from 2.1.0 replaces GNOME
Shell and GDM. Changing channels cannot reverse that migration. Stable
remains 2.1.0. The earlier private Beta 3 kit had the same version number
and different checksums. It will not receive an automatic same-version update.

| Tested file | SHA-256 |
| --- | --- |
| SaffronCore-2.2.0-beta3-x86_64.iso | `ab7bc3b08b61d016a41517f3037cae022872f1b1842d1e60460b7c6401f89746` |
| SaffronCore-2.2.0-beta3-USB.zip | `5ec27c28f36d1c348743b9539002009742f2e472b22b93642b1d45788a1ece47` |
| saffroncore-recovery-update_2.2.0-beta3_all.deb | `642d0e7ebc62a474aafb25456e92d59b71bf5cf7524c906b3cb36072f6e7f00a` |
| saffroncore-home_2.2.0~beta3_all.deb | `9f33623116e90152e80cc2c8cd3da1e270e46f054606dd24393a74fecef60b6d` |

## Upgrade paths with the release payload

- In a Secure Boot QEMU guest upgraded from 2.1.0 to public Beta 2,
  used the installed client against an isolated HTTPS copy of signed
  Testing sequence 2026121502. Prepared with the Debian index unavailable,
  cancelled, prepared again, restarted and signed in after offline installation.
  Replay was rejected. The simulated next updater changed only the updater.
- On a separate 2.1.0 system, ran the USB installer from the final ZIP.
  Used Home to check, prepare, cancel, check again, prepare and explicitly
  restart with administrator authentication. Signed in on the native desktop.
  Checked all nine ZIP entries, internal hashes and bundled instructions.
- Both paths passed APT checks with zero failed system units. Compared five
  personal files byte for byte, ownership, modes, Notes and tasks, wallpaper,
  favorites, widget settings, account and password state and edited configuration.
  GRUB menu, EFI file hashes and persistent Boot variables matched their
  baselines. Secure Boot remained enabled.

## Native desktop

An initial candidate missed the native login check. Its notification actions
could be lost after the original process exited. The shell now owns the
buttons while a bounded worker checks for updates once. After a new login
with refreshed package lists, the worker found 60 package updates and exited.
Clicking the notification opened Home on Apps & system packages. No update
was scheduled. The release tests cover opt-out, channel changes, empty
results, the lock guard, duplicate requests, Later and review-only actions.

The current-version check presented no install or restart option. Tests
covered failed and slow checks, responsive navigation, search, all 12
native device dialogs, app defaults, keyboard, accessibility, display
rollback, audio changes and service recovery, Ethernet disconnect and
reconnect, appearance, Focus, power confirmation and APK routing.
The VM logged EGL software rendering warnings.

## Image and installation

The audit matched upstream source versions for the 1,412-package image.
It checked 879 configuration files and reported no credential pattern
matches. Verified the supplementary source hashes against the signed
Beta 2 manifest. Component ownership, package identity, rejection of
corrupt payloads and retention of equal or newer dependencies passed.

A premature VM boot during the local copy of the ISO stopped in initramfs.
Discarded that guest. After the copy finished, matched the SHA-256 above
and booted separate clean guests under UEFI Secure Boot and legacy BIOS.
Both reached the native desktop and verified every embedded media checksum.
Calamares installed to a blank 40 GiB UEFI disk. The installer rejected
three characters and accepted four. After removing the ISO, an incorrect
password failed and the correct password started the desktop. The installer's
records matched for persistent boot variables and unrelated EFI files.

Verified all 12 installed package identities, native runtime and Home hashes,
the dpkg database, native-only session checks, kernel lockdown, Flathub and
zero failed system units. The desktop tests covered 13 Home pages, search
and empty results, App Library, Control Center, recent history and two
notification actions plus dismissal. In the upgraded native session,
GIO selected the SaffronCore handlers for APK and Debian packages.
GNOME Shell and GDM had residual configuration records only.

## Earlier tests of optional tools

The [development record](https://github.com/tommylikestech/SaffronCore/blob/1cc8204/docs/VERIFICATION-2.2.0-beta3.md)
covers the earlier local kit. Its Home package is byte-identical to the
one listed above. The following are those focused results. The final
release changed the native notification path and the USB guide.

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

These are virtual-machine and controlled regression tests. They cannot
certify a physical Acer, dual boot, encrypted installs, suspend, brightness
keys, battery behavior, every browser download, every APK or every GPU.
No live malware was used. File Check can miss threats and briefly exposes
a download before capture. No independent security review was performed.
The desktop migration keeps shared applications, Keyring and libraries.
No performance improvement or universal compatibility is claimed.
