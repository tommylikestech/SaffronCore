# Native desktop readiness — December 12, 2026

> Historical alpha record. See the [2.2 Beta 1 update and verification](VERIFICATION-2.2.0-beta1.md) for the current migration, source coverage and release limits.

**GNOME-free boot and password login now work in the development VM.**
Alpha23 separates the shared applications from the optional GNOME adapter.
APT actually removed GNOME Shell, GNOME Settings, GNOME session, GDM and GNOME
Software while retaining Home, the native session and user applications. The
machine rebooted into the original SaffronCore SDDM greeter and logged into the
Wayfire-based desktop with the existing password. Data, Notes, account passwords,
saved network profiles and EFI/boot state passed preservation checks.

This is local development, not production acceptance. Published 2.1, Stable and
Testing feeds are unchanged. Alpha25 is the current frozen package set. Actual
signed alpha23-to-alpha24 and alpha24-to-alpha25 updates completed through Home
and the offline restart, preserving data and keeping GNOME uninstalled. Alpha24
corrected the Home Taskbar page failure caused by a saved pin for the removed
store. Alpha25 also satisfies SDDM's theme dependency without pulling in Plasma.

## Implemented and exercised

- Shared core/schema/Ask/Home packages no longer require GNOME Shell or Settings.
  `saffroncore-gnome-session` owns the optional extension, GDM and GNOME defaults.
  Existing favorites migrate once into SaffronCore's schema without deleting the
  previous preferences or an intentionally empty Shelf.
- `saffroncore-native-desktop` assembles the native packages and SDDM/Weston login.
  Installing an ordinary update does not switch the display manager or remove
  packages. The explicit VM migration selected SDDM before removing GNOME.
- Home retains the existing native network, Bluetooth, display, sound, power,
  keyboard, pointer and clock settings. Native account management now uses
  AccountsService and polkit: real create/login, rename, promote/demote,
  lock/unlock and remove-while-keeping-files workflows passed in the VM.
- The real greeter and its compositor recover after isolated process crashes.
  The unprivileged launcher now stops after three failures in sixty seconds.
  A permanently failing compositor stopped retrying; after repairing the test
  configuration and waiting for the budget, restarting SDDM restored login.
  A visible virtual-console fallback was not established in this VM.
- The native recovery bundle includes the native session, security module,
  locker, greeter and profile. Manifest validation, installed-profile selection,
  signed download/prepare/restart and actual post-update login pass. The native
  installation retains twelve packages and excludes the GNOME adapter.
- The copied native image recipe excludes GNOME desktop/store packages and
  selects SDDM. The final alpha25 ISO booted in UEFI Secure Boot and legacy BIOS.
  A real Calamares installation to a blank VM disk completed, then booted without
  the ISO into the branded greeter. Wrong-password rejection, correct-password
  login, native lock/unlock, all thirteen Home pages and native service discovery
  passed. The installed twelve-package identities and runtime hashes matched the
  frozen artifacts; GNOME remained absent. Installer Boot-variable comparisons
  matched. This was one unencrypted UEFI installation, not a dual-boot test.

## Remaining limits

The patched login helper is pinned to an exact Debian SDDM version. A maintained
security-update policy is still required before public distribution. Native
accessibility, optional PIN authentication, advanced device settings, physical
gesture/multi-monitor testing and complete feature parity remain open. Qt live
appearance changes are inconsistent in KWrite. Deep suspend produced a blank
display with a blocked virtual-GPU worker in both GNOME and native sessions;
physical suspend/resume is unverified. An intermittent shutdown delay was traced
to xdg-document-portal/FUSE teardown; a later normal poweroff took 2.102 seconds,
which does not prove that intermittent failure fixed.

The final image's content audit passes in explicit development mode. Its public
source-coverage gate remains closed: 75 upstream binary package versions need
corresponding-source coverage added to the existing source map. The default
public audit correctly rejects that incomplete coverage. Nothing was published.

Alpha25 again passed the real kernel/UPower emulated laptop test: the icon stays
present with its percentage off or on. Alpha24 verified the battery-free desktop
and service loss/recovery. These are not Acer battery-life or
firmware certifications. Signed Debian boot components and Secure Boot/lockdown
work in the VM; physical firmware, encrypted and dual-boot installations still
require separate acceptance. No whole-desktop performance gain is claimed merely
from removing inactive packages.

Read [GNOME retirement](NATIVE-GNOME-RETIREMENT.md),
[greeter recovery](NATIVE-GREETER-RECOVERY.md) and the dated
[verification record](VERIFICATION-2.2.0-native.md). Frozen alpha22 artifacts and
their historical evidence remain unchanged. New results apply only to the
package bytes identified by their own manifests.
