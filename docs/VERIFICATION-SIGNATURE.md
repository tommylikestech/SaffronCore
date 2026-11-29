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

Final ISO boot and published-host checks are recorded below when completed.

## Resource measurement

The functionally equivalent pre-rename desktop measured 1,209.5 MiB used RAM (`MemTotal - MemAvailable`), with Shell proportional memory 407.5 MiB in this VM. The five-second idle sample used no measurable Shell CPU. This is a short VM observation, not an Acer benchmark, performance comparison, maximum usage or hardware-specific optimization claim.

The package update mechanism is not a transactional disk snapshot. Backups of selected configuration cannot recover arbitrary power-loss or disk failures. Keep personal backups; USB/local installation is recommended and online updates remain experimental.
