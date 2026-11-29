# Version One verification

Private release validation on 2026-11-29. Physical Acer Aspire 14 AI testing has not been performed. Tests use disposable QEMU/KVM disks, SeaBIOS and OVMF with Microsoft Secure Boot keys.

| Check | Observed result |
| --- | --- |
| Signed static-feed trust checks | Valid signature accepted; modified payload, wrong channel, expired manifest and oversized payload rejected. Cross-host redirects strip GitHub credentials. |
| Private GitHub download | The real client fetched and verified the Testing manifest and release asset, using a token held only in host process memory. No credentials were copied to a guest or image. |
| Existing 1.1 UEFI/Secure Boot installation → 1.2.0 | Actual offline boot completed, restarted normally, restored a deliberately removed desktop file and preserved an edited configuration file. |
| Existing 1.0 legacy BIOS installation → 1.2.0 | Same actual restart update passed with the guest network disconnected and transfer file removed before restart. |
| Private OTA 1.2.0 → 1.2.1 | Actual GitHub download, privileged verification, updater installation, offline desktop installation and normal restart completed. Replay rejected. |
| EFI integrity across USB and OTA updates | Every EFI file hash and persistent Boot-variable hash remained unchanged. |
| Invalid privileged update inputs | Damaged package and FIFO input rejected before package mutation. |
| Damaged staged offline payload | Update failed safely, consumed its one-time marker and returned to normal graphical startup without a boot loop. |
| Home, Ask Safron, update UI | Visually inspected native windows. Submitted Ask Safron request opened the expected DuckDuckGo URL in Firefox. |
| GNOME behavior | Four extensions active; Focus paused/restored notifications, preserved existing disabled state, expired correctly and restored state on extension disable. |
| Hardware reporting | Intel/AMD fallback unit tests passed. VM runtime reported AMD. No physical Intel performance benchmark is claimed. |
| Fresh live ISO | Both legacy BIOS and UEFI Secure Boot reached the GNOME desktop. Guest smoke checks passed with kernel 6.12.118+deb13-amd64. |
| Fresh disk installation, final boot artwork, final 1.2.2 OTA | Validation in progress. |

The final ISO's desktop filesystem is the same one used for the installation tests; only the USB boot artwork was corrected after an old preview label was found. The final image will be booted again before delivery.

Package updates are not an atomic disk rollback. Configuration backups are limited to package configuration; personal backups remain necessary. Existing preview verification documents refer to their respective older builds.
