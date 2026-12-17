# SaffronCore 2.2 Beta 1

13 December 2026 · Testing · x86-64 · Debian 13 · package version `2.2.0~beta1`

**Installing this beta removes GNOME Shell, Settings, Software, GDM and
their desktop integration.** [2.1.0 Stable](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.1.0)
keeps GNOME. Use a spare system or a virtual machine. Back up the whole
installation before you begin. A channel change cannot undo an upgrade.

## Upgrade from 2.1.0

1. In Home, open SaffronCore updates and select Testing. Leave the token blank.
   Check for updates, then select Download & prepare. The old client can show
   a generic preparation message. The update will switch your desktop.
2. Connect power and save your work. You can cancel before restarting in Home
   or with `sudo saffroncore-system-update --cancel`. Otherwise choose
   Restart & install. Wait for the machine to return to the login screen.
3. Choose SaffronCore Native if prompted. The session still has the Development
   label. Sign in with your existing password. Open Home with Super+I.
4. If OTA is unavailable, use the complete USB zip from the
   [beta release](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0-beta.1).
   Extract it and follow START-HERE.txt on the running OS. The ISO is for a
   fresh installation. Review partition choices before using it.

Allow at least 1 GiB free on each filesystem containing /, /usr or /var.
Preparation checks a fixed list of 64 Debian prerequisites against installed
packages and verifies the bundled files. It simulates both the installation
and the intended removal. The offline service repeats the checks, copies
system configuration and the package plan under `/var/backups/saffroncore`,
installs the native packages, checks their versions, files and dependencies,
then selects SDDM and removes only the listed GNOME desktop packages.
The migration does not run a general purge or autoremove. Independent GTK
applications, shared schemas, Keyring and hardware services remain.

If extra software requires GNOME or a package is held, check the log in Home
before retrying. A failed preparation can leave the new updater installed
and your old desktop active. After resolving the cause, use local Prepare
or `sudo saffroncore-system-update --prepare`. The configuration backup is
not a full system rollback. For a failed migration or downgrade restore
the pre-upgrade backup or VM snapshot. A power loss can interrupt dpkg.

## Evidence for this build

- ISO SHA-256 `9e90bee7446ed2c8c7d4029d28a1d907563309163dd9b3a189dd32127e0c5b69`
- Recovery package SHA-256 `a72a81d04a8200624dd78b0e13d720bb89d30e67bccd44319483464d229147e8`
- Signed text catalog sequence `2026121302`. Stable selects 2.1.0. Testing
  selects 2.2 Beta 1. No GitHub API is used by the updater.
- The ISO uses the native live-build profile. The final updater was reinstalled
  in the extracted root, the squashfs and media checksums regenerated, and
  boot metadata replayed with xorriso. The resulting image was re-extracted
  for hash comparison. The live session verified all media checksums.
- The strict image audit covered 1,412 packages including twelve SaffronCore
  packages. It checked the source map, machine IDs, account locks, home and
  network state, branding, firmware exclusions and credential patterns.
  The first source audit identified eight updated GStreamer binaries.
  After adding both source packages, all 1,400 upstream versions and the
  64 migration packages matched. The 224 new Debian source files were
  verified against authenticated indexes. See [corresponding source](https://github.com/tommylikestech/SaffronCore/blob/v2.2.0-beta.1/docs/CORRESPONDING-SOURCE.md).

### In-place migration

QEMU guests used four virtual CPUs, 6 GiB RAM and 40 GiB virtual disks.
A fresh copy of installed 2.1.0 checked the signed feed over a disposable
HTTPS server using the shipped client. Testing offered the intended build.
Stable cleared the offer. Neither check installed anything. The system-only
path prepared with a broken APT source, cancelled and prepared again. Only
the recovery package changed before the requested restart. The real offline
transaction removed 22 desktop packages and booted the SaffronCore greeter.

The wrong password was rejected and the existing password worked. Checks
compared five files byte-for-byte including Notes and Tasks, permissions,
ownership, wallpaper, font, clock, widgets, Shelf pin order, the account
and password record, and edited configuration. All matched. GRUB, EFI file
hashes and persistent boot variables were unchanged. Secure Boot stayed on.
The desktop had twelve matching SaffronCore packages, no installed GNOME
desktop or adapter, valid dependencies and no failed system services.
Replay was rejected and a simulated next updater changed only the updater.

A second VM included an application requiring GNOME Shell. The update stopped
without removing the app or scheduling a restart. Withholding the SDDM
payload also blocked scheduling. GDM remained active. After removing the
test constraint and restoring the file, local preparation, cancellation,
restart, login and preservation passed. Reoffering the same download after
local preparation hit the installed-version guard instead of the sequence
guard. The ordinary signed path separately passed the sequence replay test.

### Desktop and installation

The final ISO reached the native desktop under legacy BIOS and UEFI Secure
Boot. Home launched Calamares on a blank UEFI disk. It rejected a three-character
password and accepted four. The full installation completed with automatic
login disabled. The fresh disk was then booted without the ISO.
The installed system rejected an incorrect password and accepted the original.
The lock screen, Home device dialogs, native services, installed file hashes,
Flathub configuration and read-only update check passed. The installer records
matched before and after for boot variables and unrelated EFI files on the
blank disk. Secure Boot and kernel integrity lockdown remained enabled.

The migrated desktop passed native compositor, lock, portal and session
service checks. Real notification buttons sent both actions to the test
application. Dismissal and history worked. The native PAM lock rejected a
wrong password and returned to the session with the correct one. App Library,
Control Center and Home were inspected. All thirteen Home pages fit at 700
pixels. All ten native device and account dialogs opened and closed, including
Users once the account query finished. Audio routing, keyboard controls,
display rollback, desktop appearance, Ethernet reconnect and power changes
were exercised. Network and power commands were denied in a detached test
process and passed under the actual logged-in user service manager. A QEMU
ACPI test battery reported 55% in Home and the Shelf, including an icon with
percentages off. The battery-free guest omitted the icon. No test battery,
QA credentials or test extension ships in the product.

Home startup and a real read-only update check offered no installation when
current. Controlled UI tests covered errors, package review, busy states,
cancel and close behavior. The actual upgrade used the installed helper and
an explicit VM restart. The tests did not click every polkit prompt.

### Limits

The first internal candidate failed during the package split because Core
unpacked before the old Shell was replaced. The final updater unpacks Shell
first. Earlier candidates and their ISO files were excluded. The earlier
alpha records are historical evidence only.

Only the 2.1.0 to 2.2 Beta 1 migration and single-OS virtual installation
were exercised for this beta. Physical Acer firmware, other boot managers,
dual boot, encrypted disks, suspend/resume, real batteries, Wi-Fi, Bluetooth
pairing, gesture quality and multi-monitor hardware remain unverified.
Earlier tests found inconsistent Qt appearance changes and a virtual GPU
resume failure. Some advanced device and accessibility controls still lack
native equivalents. GNOME extensions cannot run in the native desktop.

### Follow-up performance test

After publication, a [matched VM comparison](BENCHMARKS-2.2.0-beta1.md)
measured 29.6% lower idle RAM use on the upgraded system. Home and Files
reopened at similar speeds, while the App Library took longer to appear.
These results apply to the tested virtual machines.
