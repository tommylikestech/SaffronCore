# SaffronCore Version 1 First Release verification

Validated on 2026-11-29 in disposable QEMU/KVM guests with Debian 13, GNOME 48, four virtual CPUs, 6 GiB guest RAM and VirtIO software rendering. Internal versions: desktop **1.2.10**, updater **1.2.10-1**. Actual Acer Aspire 14 AI hardware is unavailable; no hardware compatibility or firmware-repair guarantee is claimed.

## Rename and existing installations

- A real installed legacy desktop 1.2.9 migrated through the new local recovery package, offline boot and normal reboot. Old desktop/updater packages and obsolete launchers were removed. The new os-release diversion was correct and the dpkg audit was clean.
- The migrated account retained its username/password. Notes and Tasks matched their pre-upgrade SHA-256. Favorites, extension identity, icon theme and wallpaper paths migrated; a saved disabled desktop-card preference survived.
- A modified vendor autostart configuration was backed up and retained at its renamed path. A subsequent complete offline reinstall restored a deliberately missing application file and kept local configuration edits.
- Non-administrator preparation and foreign offline markers were rejected. Prepare, cancel and re-prepare worked. Removing the original transfer package before reboot did not prevent installation.
- Current source, UI, package identities, application IDs, extension schema, service/Polkit names, artwork labels, update URLs and repository use SaffronCore. Explicit migration code and historical signed artifacts retain old identities as documented in [NAME-MIGRATION.md](NAME-MIGRATION.md).

## EFI and firmware access

- The test disk contained a valid second-OS loader fixture, its Boot entry in BootOrder, an unrelated EFI file and a custom GRUB menu entry. It was rebooted before the update to establish that the fixture survived firmware cleanup.
- GRUB menu bytes, every EFI file hash and all persistent Boot-variable hashes remained identical across the desktop migration and subsequent update. BootCurrent is intentionally excluded because it describes the current boot.
- The actual **Restart into firmware settings** updater command reached OVMF setup. Returning to normal startup preserved the boot-state comparison. Secure Boot remained enabled and kernel lockdown remained in integrity mode.
- After a fresh final-ISO installation, the real renamed Calamares bootloader job was run again against the disposable disk with an existing fallback directory and unrelated EFI-file fixture. Signed GRUB installation under `EFI/SaffronCore/` completed with `--no-nvram`; fallback files, unrelated files and every recorded Boot variable were unchanged.
- The fixture is not a Windows installation. These results do not establish physical Acer dual-boot, BIOS-key, Wi-Fi, suspend, fingerprint or battery compatibility. Online APT maintenance can update kernel/bootloader files under the documented no-NVRAM policy; it is broader than the desktop-only USB update.

## Desktop and applications

- 71 GSettings defaults validated with zero errors. Python compilation, JavaScript syntax checks, search-ranking tests and installed-system smoke checks passed.
- The new extension was ACTIVE with the two supporting extensions. Home, app library, shelf and sign-in were visually inspected at 1280×800. Maximized applications retained accessible window controls below the Productivity Bar.
- GDM showed the real account's personalized Hello and frosted clock. An incorrect password produced a PAM authentication failure; the correct password logged in. Authentication remains GDM/PAM.
- Focus restored previously enabled/disabled notifications, expired correctly, handled explicit preference changes, survived lock and cleaned up on disable. Protected shell actions and activity publishing were rejected while locked.
- Real MPRIS fixture controls recorded previous=1, next=1 and pause=1. Productivity API tests rejected invalid IDs, oversized/control-character text, invalid/nonfinite progress and too many actions. A valid activity appeared, rate limiting applied, and Pause was delivered back to its publishing connection.
- Local Notes storage tests covered UTF-8 data, private file permissions, failed saves and corrupt input. Settings tests preserved custom wallpaper, icons, favorites and unrelated extensions, and confirmed migration idempotence.

## Updates and delivery

The USB ZIP and static-host ZIP contain their exact listed file sets and pass every internal SHA-256. The installer script passes Bash syntax checking. Signed-catalog trust and real HTTPS transport tests pass. The new catalog is Testing-only; Stable is intentionally empty until owner testing and explicit promotion. The historical feed is archived under `updates/legacy/` with its original signed bytes.

- The final ISO booted successfully in both SeaBIOS and Microsoft-key OVMF Secure Boot. Both live desktops passed smoke checks, version/payload checks and every embedded ISO checksum. The initramfs contains both Intel and AMD early microcode, independent of the build machine's CPU. Boot menus, live username, installer branding and ISO volume/application labels use SaffronCore.
- A fresh installation from that final ISO completed all 38 Calamares jobs on a disposable 40 GiB UEFI disk. After removing the ISO, the installed disk booted with Secure Boot enabled and integrity lockdown. The password chosen in the installer logged into the named account through GDM; the Hello and Welcome screens showed its real name. Installed-system and desktop smoke checks passed, including locked root, no passwordless sudo or autologin, removed live-installer packages, Debian update sources, zram, graphics/microcode packages and three active extensions. A new BIOS-mode disk installation was not repeated for this release.
- The actual installed client fetched the new private raw-file endpoint, verified catalog sequence **2026113008**, and downloaded the **520,996-byte** recovery package. Its SHA-256 is `e6cd9fc90c327a0fb565503a11e7e030526a8781d980953905865883a2624ee7`. No GitHub API discovery was used.
- The final package bytes include the desktop-card refresh fix and a migration guard so a damaged updater preference file cannot block Notes. Those bytes were installed in the test guest, rebooted normally, passed desktop/dpkg checks and retained identical boot-state hashes. Isolated migration tests retained conflicting old/new data copies instead of overwriting either.

## Resource measurement

The functionally equivalent pre-rename desktop measured 1,209.5 MiB used RAM (`MemTotal - MemAvailable`), with Shell proportional memory 407.5 MiB in this VM. The five-second idle sample used no measurable Shell CPU. This is a short VM observation, not an Acer benchmark, performance comparison, maximum usage or hardware-specific optimization claim.

The package update mechanism is not a transactional disk snapshot. Backups of selected configuration cannot recover arbitrary power-loss or disk failures. Keep personal backups; USB/local installation is recommended and online updates remain experimental.
