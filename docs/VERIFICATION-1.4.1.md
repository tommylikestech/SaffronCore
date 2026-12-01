# SaffronCore 1.4.1 verification

Tests used disposable QEMU/KVM guests on an AMD host, with 4 virtual CPUs,
6 GiB RAM, Debian 13 and GNOME Shell 48. UEFI tests used OVMF Secure Boot.
This is a maintenance release of the 1.4.0 base, not a new kernel or installer.

## Notifications and motion

- The actual GNOME notification banner expanded from scale 0.88 × 0.345 to
  full size, then retreated through intermediate scales after GNOME's timeout.
  The Productivity Bar was hidden during the banner and restored afterward.
  Arrival and retreat samples accompany the release in `notification-tests.json`.
- Left, center and right positioning passed. Disabling the new presentation
  or the bar restored ordinary GNOME banners. Normal notifications were
  suppressed by Do Not Disturb and Focus. Reduced motion left no intermediate
  scale or outstanding reveal transition.
- Replacement notifications retained their updated title. Disabling and
  re-enabling the extension restored the native tray and allowed subsequent
  banners to appear normally. Clicking the real notification action delivered
  `ActionInvoked` with the original action ID to its application fixture.
- Locking hid the banner, library, bar and shelf; no banner title remained in
  the visible tray. GNOME retains its lock-screen privacy and urgency policy.
- Software-rendered QEMU normally disables Shell animations. A separate,
  test-only extension enabled them for transition sampling; it is absent
  from the packages and ISO. Reduced-motion tests switched them off again.

## App library and Ask

- Real libinput events from virtual uinput touchpad and touchscreen devices
  changed pages in both directions. Repeated swipes stayed within the first
  and last page without launching icons. Mouse dragging also passed. Clicking
  outside closed the library and disabled its swipe handling.
- Page Up/Down changed pages; at page four of a six-page layout only three
  neighboring page actors remained allocated. Hidden pages cannot receive
  keyboard focus. The test fixtures and host controller are under `tests/`.
- Real GTK checks verified that Ask expands/shrinks its result area, scrolls
  the keyboard selection into view, retains selection across result refreshes,
  and does not launch a stale result if Enter is pressed during search debounce.
- The interface was inspected at 1280 × 800, 1024 × 768 and 1920 × 1080 at
  200% scaling. The app library, Ask results and footer fit those work areas.
- Existing local-search ranking, desktop layout and signed update tests pass.
  All project Python and Shell JavaScript parse successfully. Browser search
  remains explicit; the release does not restore inline search-engine feeds.

## In-place update

The exact 550,586-byte recovery package was fetched by an installed 1.4.0
client over a local HTTPS static-file fixture using the shipped public key.
The production-signed catalog has sequence **2026113024**, with Stable entry
**2026113023** and Testing entry **2026113024** for 1.4.1. No API was used.

Preparation rejected damaged bytes and non-regular package input. The normal
offline reboot then installed 1.4.1 and returned to password login. Five
personal file fixtures, Notes/tasks, file ownership and modes, favorites,
wallpaper, font, widget preference, account/password record and an edited
configuration file were retained. The GRUB menu, every EFI file and persistent
Boot-variable hashes were unchanged. Secure Boot remained enabled, installed
system checks passed and replay of the completed update was rejected.

Earlier upgrade paths and the unchanged bootloader policy are covered by
the [1.4.0 record](VERIFICATION-1.4.0.md). This release's complete payload
supports older SaffronCore clients; legacy Saffron package names still need
the USB/local migration once. The direct new upgrade test was 1.4.0 → 1.4.1.

## ISO, installation and publication

ISO SHA-256:

```text
221398375535e38816a7ed73fe7d097e396413f563ffb71ea49dbf11cd361422
```

- The exact 2,135,228,416-byte ISO booted as a raw USB image with UEFI Secure
  Boot and as optical media with legacy BIOS. Both passed graphical, service,
  extension, identity, bundled-updater and embedded-media checksum checks.
- A fresh erase-disk installation completed through the actual Calamares UI on
  a disposable 40 GiB disk. The installed system booted without the ISO and
  accepted the chosen account password. Secure Boot stayed enabled, root
  remained locked, automatic login was disabled, the live account and installer
  were removed, and installed/desktop smoke checks passed. The installer's
  before/after Boot-variable and protected EFI-file records matched.
- The squashfs and manifest inside the ISO match the audited image tree.
  All 1,628 upstream binary versions among its 1,630 packages have corresponding
  source in the existing public archives. Both Intel and AMD microcode are present.
- The image contains no test accounts, populated machine IDs, network
  credentials, SSH host private keys or extracted b43/b43legacy firmware.
  Package auditing is clean. Finished GRUB defaults preserve an installation's
  unique loader identity and match the source package.
- Both complete update ZIPs have exact inventories and valid internal
  checksums. The updater embeds the exact desktop package. Packaged project
  sources match this release's source tree. The original artwork is unchanged.
- Source and package/archive credential-pattern scans had only the two existing
  dummy example-domain test URLs, with no unresolved findings. Signed release
  checksums and build provenance accompany the downloads.

Physical Acer firmware, real touch hardware, Wi-Fi, suspend, fingerprint readers
and every dual-boot layout remain outside this VM coverage. The installer and
boot policy are unchanged from 1.4.0; its alongside-installation and shim-update
preservation tests are historical evidence, not a new 1.4.1 dual-boot test.
No performance benchmark or universal hardware/security guarantee is claimed.
Use backups and review the [risk notice](../RISK-NOTICE.txt).
