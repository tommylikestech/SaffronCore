# SaffronCore 2.2 Beta 4 verification

15 December 2026 · Debian 13 · x86-64 · Testing · `2.2.0~beta4`

[Prerelease](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0-beta.4) · [Upgrade guide](BETA-2.2.0-beta4.md) · [Corresponding source](CORRESPONDING-SOURCE.md)

Back up before upgrading. Stable remains 2.1.0. Moving from 2.1 to Testing replaces GNOME Shell and GDM with the native Wayland desktop and SDDM. Switching channels cannot reverse the migration.

| Frozen file | SHA-256 |
| --- | --- |
| SaffronCore-2.2.0-beta4-x86_64.iso | `fa3aa6f124b73e8f85b64689134501b5a2a6eeec486bdea71b94186989be4b2a` |
| SaffronCore-2.2.0-beta4-USB.zip | `cd1c991ab36b9982b956bc3fd81a9e08d21c36205db5d1a648359ce3513f178f` |
| saffroncore-recovery-update_2.2.0-beta4_all.deb | `32a146a2fdc6d4d320ced782580968f2e03f9a9b6ae5cfd02c24a5d4e0acae3e` |
| saffroncore-home_2.2.0~beta4_all.deb | `a7f5c4c09434b82f3e3aff8195548bdf20c53aa8116f315bbee186f644a1afdf` |

## Android and Shelf in the upgraded desktop

An earlier, unpublished candidate could request launch while Android was still compiling F-Droid. The launcher entry and the package list appeared too early on cold boot. Android logged a frozen package and returned to its launcher. We added a check for pending Android installation sessions, a launcher stability check and a regression test, then rebuilt and retested the package, USB archive and ISO above.

- In a Secure Boot QEMU guest with opt-in Vanilla Waydroid enabled before upgrading from Beta 3, double-clicked the official F-Droid 2.0.3 APK in Files. Reviewed the signer and selected **Install & open**. Android recorded the package addition before the launch request. F-Droid reached the foreground and displayed its notification permission prompt.
- Loaded the catalog, searched for Fossify Calculator Beta, downloaded it, explicitly allowed F-Droid as an installation source in that guest, and confirmed the Android installer. **Open** launched `org.fossify.math`. The calculator displayed 16 for 8 × 2.
- Stopped the Android session. Opening the same APK started F-Droid again without a second installation prompt. Android reported the same installed package path. Also tested **Get F-Droid** against the official site with F-Droid already installed. The download passed the package and signer checks and opened the existing app.
- In App Library, right-clicked F-Droid and chose **Pin to Shelf**. Dragged it from last to first, checked the saved order and moved it right using the menu. The pinned shortcut opened F-Droid from a stopped session. Right-clicked the running Android Apps icon and pinned it too. Both pins and their order survived a restart and password sign-in.

## Upgrades and desktop checks

- Used the actual Beta 3 client against an isolated HTTPS copy of signed Testing sequence `2026121503`. Downloaded the exact update above. Prepared with the Debian index unavailable, cancelled, prepared again, restarted and signed in after offline installation. The updater rejected replay. A simulated future updater changed only the updater package.
- Verified all nine USB bundle entries, the checksums, embedded instructions and recovery package. Ran the extracted installer on a separate installed 2.1.0 guest. In Home, checked for updates, prepared, cancelled, checked again, prepared again and explicitly restarted with authentication.
- Both upgrades retained the five file fixtures byte-for-byte, Notes and tasks, ownership and modes, favorites, wallpaper, widget preference, account and password, and modified configuration. The F-Droid APK also survived the Beta 3 upgrade. APT checks passed. The recorded GRUB menu, EFI files and persistent Boot variables stayed unchanged and Secure Boot remained enabled.
- Ran 22 installed desktop test scripts covering the new launcher and Shelf regressions, all twelve native settings dialogs, accessibility, defaults, network disconnect and reconnect, audio, keyboard, display preview, appearance, notifications, updates, Focus and power controls. Verified all thirteen Home pages at 700 pixels wide, local search and empty results. Opened the six integrated settings routes including privacy and security. The native session has no Printers panel. Physical printing remains untested.
- Checked the no-update state with installation hidden, failure states, APK and Debian file handlers, the visible desktop, App Library and controls. Invoked the default and completion actions and dismissed an item in notification history. A real login check found 60 available packages. After the worker exited, the notice opened **Apps & system packages** without staging an update.

## Installation and scope

- Booted the release ISO in QEMU under UEFI Secure Boot and legacy BIOS. Both live sessions passed all embedded media checksums and the version and signed update endpoint checks.
- Completed a fresh Calamares installation on a blank 40 GiB virtual disk under UEFI. The installer rejected three-character input and accepted four. Booted without the ISO. The installed greeter rejected an incorrect password and accepted the correct one. Recorded Boot variables and unrelated EFI files were preserved. Secure Boot and kernel integrity lockdown were active.
- All twelve installed package identities and the checked native and Home files matched the local build. One initial post-login test run stopped after service discovery. A full runtime rerun on the same unchanged installation passed, including Home, native compositor, services, account separation, bootloader, Debian sources and live installer removal. Flathub was present and systemd reported zero failed system units. Virtual graphics emitted software fallback warnings.
- Checked package ownership, recovery dependencies and corrupt payload rejection, image contents, boot file consistency and source coverage. Reused unchanged components and corresponding source archives after checking their provenance and hashes. The release includes a separate signed checksum manifest.

These are virtual machine results. They do not establish compatibility with a particular Acer laptop, GPU, touchpad, Wi-Fi adapter, firmware, battery, printer, encrypted installation or dual-boot layout. Android remains experimental. F-Droid and the calculator were downloaded for testing only. The ISO does not include them or Google services. ARM-only apps, split APKs and apps that need Google services may fail. No physical performance or battery-life claim is made.
