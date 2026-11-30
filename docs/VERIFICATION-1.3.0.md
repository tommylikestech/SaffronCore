# SaffronCore 1.3.0 verification

**Historical report:** all uploaded v1.3.0 release files have been removed. See the [removed-file inventory](REMOVED-1.3.0-FILES.md) and [current 1.3.1 verification](VERIFICATION-1.3.1.md).

Tested on 29 November 2026 in disposable installed Debian 13 / GNOME 48 / Wayland QEMU guests, with 4 virtual CPUs, 6 GiB RAM and OVMF Secure Boot enabled. This release is a desktop/updater package update. No new ISO or physical Acer test is claimed.

## Installation and preservation

- The installed 1.2.12 / 1.2.12-1 client downloaded a signed 1.3.0 catalog and payload anonymously over ordinary HTTPS. Its legacy combined update path prepared the update. The new UI initially showed only Check; after checking the staged payload it exposed Restart & install. Authentication, offline startup installation, automatic return to normal startup and password login succeeded.
- A separate candidate run exercised the new privileged **system-only** path with the same updater implementation. That path succeeded with an intentionally broken APT index source present, while every other installed package version stayed unchanged. The broken test source was removed before reboot. Final offline installation, normal login and replay rejection passed.
- The final payload was fetched from immutable revision `d40da0e`, verified at catalog sequence **2026113013**, and passed the complete old-client OTA and reboot sequence again after a final media-contrast adjustment. Five personal files (document, binary picture, editor settings, Notes/tasks and custom wallpaper) retained their exact hashes, owners and permissions. Account UID/GID/home and the password-record hash matched. The modified autostart conffile and desktop preferences remained. Existing favorites retained their order; Home was appended once. An explicit later unpin remained unpinned when the session migration was run again.
- GRUB menu, all EFI files and persistent Boot-variable hashes matched before and after all tested update runs. Secure Boot remained enabled. No disk was formatted and no firmware image was flashed.
- Final installed desktop and updater both report **1.3.0**. The package database audit is clean. Re-preparing the current release is rejected with “already up to date”; no restart update is scheduled. Another updater's marker ownership checks remain in place.

## Updater checks

- State tests cover equal, older, empty, unavailable, newer, local and prepared releases. Equal/older/empty/error states offer no installation. A verified newer local payload remains available if the online check fails.
- The real GUI checked Debian packages using Polkit authentication against a signed disposable APT fixture. Checking left the installed version unchanged and showed the available upgrade and new dependency. Installation then upgraded those two packages, preserved a held package and created no offline restart marker.
- A broken package-index source stopped maintenance and produced an error without scheduling a restart. GRUB's no-NVRAM/no-forced-fallback policy remained configured.
- Damaged payload and FIFO input were rejected before package mutation. Existing signature, expiry, channel isolation, URL/credential boundaries and tampering tests pass. Replay of an applied release was rejected.
- The USB ZIP and static hosting ZIP have complete file lists and matching checksums. The portable site includes every catalog-listed package, including historical withdrawn entries. The updater package includes the complete verified desktop payload.

## Desktop and search

- Real settings/actor tests passed for individual widgets, all widgets hidden, left/right placement, taskbar size/alignment, compact bar placement, hidden reveal edge, no reserved top strip, menu-effect switching and a configured five-minute Focus timer.
- Home's new customization pages, native accent/clock options, taskbar controls and search switches were inspected in the running desktop. The app is pinned once on upgrade. New screenshots are actual captures, not design mockups.
- Super+K opened the compact GTK window. Local search found the preserved document and picture by filename. An explicit web query returned Bing results inside Ask, and selecting a result opened Firefox. Unit checks cover ranking/Unicode, filename scope/cancellation, query encoding and rejection of unsafe URLs/XML. No network query is made by the local typing path.
- An MPRIS fixture confirmed one pause, one next and one previous request after expanding the track. The bar hides while the calendar/control center is open, over applications unless revealed, in multitasking and while locked. Its existing activity API remains version 1.
- Lock testing preserved Focus and blocked launcher/Focus actions. Focus expired and restored banners while locked; password unlock succeeded. The final session journal contained no JavaScript errors or disposed-object warnings during the tested desktop workflows.
- Python/JavaScript/shell syntax checks, strict GSettings schema compilation, version synchronization and package text line-ending checks passed. Existing layout/ranking tests and the online catalog tests passed.

## Artifact identities

| Artifact | SHA-256 |
| --- | --- |
| `saffroncore-desktop_1.3.0_all.deb` | `c52932c0e9f28fe71349b19a09b54b7a94889db94095a812802779c2390a146e` |
| `saffroncore-recovery-update_1.3.0_all.deb` | `8701423202675d1102f448c79e20ac4c53445134e927e7a86ebff2e215bda87d` |

## Limits

These tests do not certify Acer firmware access, physical Intel/AMD power behavior, Wi-Fi, suspend, fingerprint readers, arbitrary media players or every dual-boot layout. Package installation is not atomic rollback; power loss or unrelated APT changes can still cause failures. No new RAM/performance benchmark is claimed.

Ask provides native inline result lists, not a full embedded browser or AI answers. Its external provider can change, block requests or rate-limit; failures offer an explicit browser fallback. Filename search is bounded and excludes hidden folders and symlinks, so it is not a complete index. Menu surfaces are tinted/translucent; they do not introduce a separate backdrop-blur renderer.

The original ISO's boot splash can show fallback glyphs for its progress text in the VM; the offline log retains the actual messages. This release does not rebuild that ISO or claim to fix unrelated firmware/boot-splash behavior. [Risk notice](../RISK-NOTICE.txt) · [Release guide](VERSION-1.3.0.md) · [Screenshots](SCREENSHOTS.md).
