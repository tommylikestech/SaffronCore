# SaffronCore 1.1 Testing verification

Tested on 2026-11-29 local time / 2026-11-30 UTC in disposable QEMU/KVM guests: Debian 13, GNOME Shell 48, four virtual CPUs, 6 GiB RAM, Wayland and VirtIO software rendering. Product version **1.1** uses desktop **1.2.12** and updater **1.2.12-1**. No new ISO was built for this desktop update. The physical Acer Aspire 14 AI remains untested.

## OTA and personal data

An installed Version 1 disk (desktop 1.2.10) downloaded the first 1.1 candidate through the real installed client, completed Debian package maintenance, staged the desktop update, restarted into the offline installer and returned to normal GDM login. A startup visibility defect was then found and corrected. The same disk downloaded the final 1.2.12-1 package through the signed HTTPS feed and completed the full offline restart again. The intermediate 1.2.11-1 candidate is withdrawn in the signed history; the public default feed selects only the final candidate.

- Before updating, the test saved hashes of five personal files: a UTF-8 document, a binary picture fixture, editor preferences, Notes/Tasks data and a custom wallpaper. All five remained byte-for-byte identical after both updates, including ownership and permissions.
- Saved favorite apps, wallpaper URI, clock format and the hidden-widget preference survived. The account UID/GID/home and password-record hash were unchanged; the same password logged in through GDM. An edited system autostart configuration also retained its exact hash.
- The corrected build kept hidden widgets hidden after login and overview transitions. This tests the displayed result as well as the stored setting.
- The final status reported complete, offline markers were removed, GDM started normally and `dpkg --audit` was empty. A repeated installation of the same signed release was rejected. Damaged downloads and nonregular input files were rejected before package changes.
- The client used an ordinary HTTPS `releases.txt` and direct package file, without a token or GitHub API. The final feed sequence is **2026113010**. Stable has no releases; Testing is opt-in and publicly readable.

Final updater: **526,172 bytes**, SHA-256:

```text
48b4bdc544648323d7334bf9a858073c9af17a5429774c9d0c3de92c145a94a7
```

## Boot preservation

Across the OTA restart sequence, the GRUB menu, every EFI file and all persistent Boot-variable hashes matched their pre-update baseline. BootCurrent is excluded because it records the current boot. Secure Boot remained enabled and kernel lockdown remained in integrity mode. No firmware image was flashed. These VM results do not establish physical Acer BIOS access, Windows dual-boot or resistance to a power failure.

## Desktop controls

- The idle Productivity Bar measured 352 × 39 logical pixels. It appeared on the empty desktop, hid when an app had focus, reappeared at the top edge and hid when the pointer left. Super+B and Escape provided keyboard access. Fullscreen and overview hid both the bar and its reveal edge. Applications retained the full top work area.
- The actual installed extension passed independent clock/calendar/Focus settings, all-widgets-hidden, bar position/off, taskbar alignment and icon-size checks. Hidden controls remained hidden through login/overview transitions.
- Real pointer dragging reordered pinned apps persistently. The context menu moved apps, and widget × controls removed individual widgets. Home provided restoration switches, a pinned-app editor, icon sizing, alignment, transparency and bar visibility settings.
- The overview showed one SaffronCore shelf; the GNOME dash was hidden with zero allocated height. Disabling the desktop extension restored GNOME's dash during workflow testing.
- MPRIS fixture controls recorded one previous, next and pause action. The Productivity API rejected malformed/oversized input and invalid progress, enforced rate limits and delivered a valid Pause action to the publishing client. Focus notification behavior and lock/unlock workflows passed on the development candidate; final-package smoke, visibility, fullscreen and settings checks passed after OTA.
- All desktop extension JavaScript and package/test Python parsed successfully. Layout tests and five signed-feed/HTTPS transport tests passed. The USB and static-host ZIPs passed exact-file-set and every-checksum validation.

![Minimal desktop with widgets disabled](screenshots/1.1-desktop-minimal.png)

![Taskbar customization](screenshots/1.1-taskbar-settings.png)

![Notes retained after OTA](screenshots/1.1-notes-preserved.png)

## Limits and observations

With apps closed and widgets disabled, the final VM used **1,181.3 MiB** of RAM (`MemTotal - MemAvailable`); Shell proportional memory was **379.6 MiB**. A five-second idle sample measured **0.2% of one CPU core**. This is a short observation in software rendering, not an Acer performance benchmark or a maximum-memory claim.

VM logs included software-rendering, allocation and greeter shutdown warnings; no active desktop crash occurred during the final checks. The existing boot splash displayed missing glyphs in its update-status line, while the graphical updater and retained log displayed readable progress. Multi-monitor arrangements, HiDPI, physical GPU/media acceleration, Wi-Fi, suspend, fingerprint and battery life still need hardware testing.

The updater is not a transactional disk snapshot. Keep a personal backup. USB/local installation is the recommended fallback; online updates remain experimental. Earlier ISO/firmware tests are recorded separately in [Version 1 verification](VERIFICATION-SIGNATURE.md), and the publication review is in [PUBLIC-RELEASE.md](PUBLIC-RELEASE.md).
