# SaffronCore 2.2.0 Stable verification

The checks below cover the 2.2.0 Stable artifacts built on 16 December
2026 in US Central time. Earlier 2.2 beta results are separate. The local
Beta 5 candidate was superseded before publication. Stable and Testing
both offer the same 2.2.0 recovery package, sequence 2026121603 for the
catalog. The catalog expires on 17 March 2027 UTC.

## Frozen SHA-256 values

| Artifact | SHA-256 |
| --- | --- |
| Recovery package | `0d9e5c69e0701af2912b21dd2bb33f26fd64bbf387f78d886a2f7d9e349ab935` |
| USB ZIP | `8610935e5c07639bdef8814682e1b634dfdeb77fa55ef394ce2dc67f4efd25b6` |
| x86-64 ISO | `2afd1f2dc3de72432c9705b5a2d364e637de3465092280d8a3e1d60a599b35b9` |
| Live root filesystem | `1c056438f63c1b54e40eef1c144affc35f4fd1cfdca6bf1126d58c448f2c92b2` |
| Signed catalog | `82625eefec94a32d613821fc2262b592fd7bcdfa70650647a40fb1ca7d05c11d` |

Use the release’s SHA256SUMS and detached signature. With an independently
trusted copy of the SaffronCore public key, run the following in a folder
containing the manifest, signature and downloaded artifacts.

```sh
openssl pkeyutl -verify -pubin -inkey update-key.pem -rawin -in SHA256SUMS -sigfile SHA256SUMS.sig
sha256sum --ignore-missing --check SHA256SUMS
```

Verify that every file you intend to use appears with an OK result. A key
downloaded from the same place as the files needs independent validation.

## Upgrade and installation tests

- **Stable update from 2.1.0** and **Testing update from published Beta 4**.
  Disposable installed QEMU guests fetched the signed text catalog and bytes
  over an isolated HTTPS fixture. Both prepared, cancelled, prepared again,
  rebooted through the offline installer and accepted the previous password.
  The system-only path left Debian maintenance separate. Both rejected replay
  and passed simulation of a subsequent updater package.
- **2.1.0 local update.** Verified all nine ZIP entries, instructions,
  internal checksums and package equality. Ran the extracted INSTALL-USB.sh,
  then used Home and real authorization dialogs to check, prepare, cancel,
  prepare again and restart. The USB test used the unpacked kit inside the
  guest, without booting external media.
- **All three upgrades.** Compared five personal files, ownership, permissions,
  Notes and tasks, wallpaper, favorites, widget preferences, account state
  and a modified configuration file. The fixtures survived. APT checks passed.
  GRUB menu, EFI file and persistent boot-variable hashes matched the saved
  state. Secure Boot remained enabled.
- **App switch.** On the upgraded Beta 4 fixture, APT installed 61 packages
  and removed 71 after approval. Counts depend on the original installation.
  A second preview had nothing left to change. Reboot, login, data checks,
  networking, display manager and boot checks passed. Tested protected-package
  and extra-removal rejection. Restoration of every optional app and conversion
  of old app data were not tested.
- **ISO.** Booted the frozen ISO using UEFI Secure Boot and legacy BIOS.
  Verified the embedded media checksums on both. A first BIOS checksum
  command exceeded the remote test runner’s 50-second timeout. A separate
  in-guest run completed successfully. Calamares installed to an empty
  virtual disk under UEFI. Rebooted from the disk, rejected a wrong password,
  accepted the correct one and verified the twelve installed package identities,
  runtime hashes, Debian sources, installer removal, Secure Boot, Flathub,
  account separation and absence of failed system units.

## Desktop and security checks

- Exercised the real SaffronCore desktop, App Library, Control Center, Home
  search, empty results, navigation and all thirteen Home pages at 700 pixels.
  Opened all twelve native device dialogs, including user/password controls.
  Tested accessibility bindings and default-app selection. Confirmed no
  battery was reported in the desktop VM. Physical laptop behavior is untested.
- Checked current and offline failure states in Home. A real post-login
  notification opened Apps & system packages after the checker exited.
  Checking did not schedule an update. A notification fixture confirmed the
  Productivity Bar delivered a selected action. Restoring an expired banner
  through makoctl did not reproduce the original click, so the login check
  was repeated with a fresh notification.
- Verified File Check on a disposable guest with real ClamAV definitions.
  Both a harmless EICAR test file and a ZIP containing it were flagged and
  held. A clean file returned to Downloads. Scrolling through notification
  history and clicking Review in Security opened the correct Home page.
  These fixtures do not measure detection of other threats.
- With actual gocryptfs mounts, checked encryption of content and names,
  wrong passphrases, a copied store, backup access, block damage, missing
  configuration, busy mounts, occupied paths and symlinks.
- Verified APK associations, errors and multiple-file handling. On the
  upgraded VM with Vanilla Waydroid enabled, double-clicked the external
  F-Droid 2.0.3 APK in Thunar. The signer review appeared. Install & open
  launched the application, confirmed by Android’s foreground activity.
  Tested pointer aliases, sizes, frames and XWayland resources.
- Home lacks a printer panel. After the clean installation checks, installed
  CUPS and system-config-printer from Debian in the VM. The scheduler ran
  and the graphical queue manager opened. No physical print job was tested.

## Distribution and scope

Version synchronization, native and legacy profile checks, package ownership,
updater integrity, signed catalog parsing, source correspondence and image
audit passed. The mapping covers 1,410 upstream binary packages from 854
source package versions. All 64 migration dependencies matched it. The
release notices archive reproduces all 1,422 installed package copyright
files. The four older source archives and both older supplementary archives
matched their checksum records. The new supplement has 105 files for 34
source versions. The separate Syslinux media modules were compared with
the Debian binaries, excluding the patched boot information table.

[How it’s built](HOW-ITS-BUILT.md) explains the inherited components.
The release reuses unchanged compiled Wayfire, lock and greeter-recovery
components with updated package metadata. It is not a byte-for-byte
reproducible-build claim. See [source locations](CORRESPONDING-SOURCE.md).

These are VM results. Physical Acer firmware, encrypted installs, dual boot,
real battery life, graphics hardware, Wi-Fi, Bluetooth pairing, touchpad
quality, suspend and external displays remain unverified. Android compatibility
is experimental. No performance comparison for Stable was conducted. A
package inventory and license check cannot certify legal compliance worldwide.
