# Version One verification

Historical record for the original 1.2.0 image and 1.2.4 private test. See [current Version 1 verification](VERIFICATION-TEXT-UPDATES.md) for the text-file updater and the current release.

Validated on 2026-11-29 using disposable QEMU/KVM disks, SeaBIOS and OVMF with Microsoft Secure Boot keys. The physical Acer Aspire 14 AI has not been tested.

| Check | Observed result |
| --- | --- |
| Final ISO | Both final BIOS and UEFI Secure Boot live sessions passed desktop smoke checks. Every embedded file checksum passed. Final desktop/updater versions are 1.2.0 / 1.2.0-1; the updater files and pinned public key passed integrity checks. |
| Fresh BIOS and UEFI installations | Offline Calamares installations completed on empty virtual disks. Both booted from disk, accepted the chosen account password, retained locked root/no passwordless sudo, and passed installed-system checks. |
| Secure Boot fallback | The installed UEFI disk booted with fresh Microsoft-key firmware variables, without a SaffronCore-specific boot entry. Secure Boot remained enabled and kernel lockdown was active. |
| Existing EFI paths | A second real signed GRUB install preserved an existing fallback directory, unrelated EFI files and every Boot-variable hash. |
| Firmware settings | The explicit firmware restart action reached OVMF setup after the update. This verifies the VM route, not Acer hardware. |
| USB/local update | Existing SaffronCore 1.0 BIOS and 1.1 Secure Boot installations completed actual restart updates with networking disconnected/transfer files removed, restored a missing desktop file and kept edited configuration. |
| Final private OTA build | Actual signed GitHub Testing download (1.2.4-1), privileged re-verification, updater installation, offline desktop installation and normal startup passed on BIOS and UEFI systems. BIOS upgraded from the ISO baseline 1.2.0; UEFI upgraded from the preceding test. |
| Update boot integrity | All EFI file hashes and persistent Boot-variable hashes stayed unchanged across USB/OTA updates. |
| PackageKit coexistence regression | Fresh-install testing exposed PackageKit clearing the former /system-update marker. The final updater uses /etc/system-update. An explicit PackageKit cancellation preserved SaffronCore's scheduled update, which completed after reboot. A later foreign schedule remained untouched while SaffronCore yielded without installing concurrently. |
| Failure handling | Altered/expired/wrong-channel manifests, corrupted package bytes, nonregular input and replay were rejected. A corrupted staged offline payload returned to graphical startup without an update loop. |
| Desktop | Four extensions active; Home and update windows visually inspected in light/dark appearance. Ask SaffronCore opened the expected DuckDuckGo request in Firefox. Focus restored prior notification preferences, expired correctly and cleaned up on extension disable. |
| Hardware logic | Intel/AMD fallback unit tests passed; runtime VMs reported AMD. No physical Intel performance benchmark is claimed. |
| USB bundle | ZIP contains the complete recovery package, local installer, checksums, installation instructions, password recovery guide, private OTA guide and risk notice. Archive integrity and installer syntax were checked. |

The final desktop changes following the disk-install tests were boot-artwork/Night-theme contrast fixes and the updater scheduling fix. They were exercised through actual installed-system updates and final live-image checks. Installer/bootloader code and the Debian kernel were unchanged. Kernel: 6.12.118+deb13-amd64.

Earlier private prereleases 1–3 are superseded; use test 4. Earlier preview verification documents refer to those older builds. Updates are not atomic disk snapshots: configuration backups do not replace personal backups. Wi-Fi, sleep, fingerprint readers, battery behavior and the actual Acer firmware still require physical testing.

Historical screenshots from this test run; see the [current gallery](SCREENSHOTS.md) for SaffronCore 1.1.

![Historical SaffronCore Home test](screenshots/archive/home.png)

![Firmware setup reached in the disposable UEFI VM during the historical test](screenshots/archive/firmware-qa.png)
