# SaffronCore

**[Download 1.4.1 Stable](https://github.com/tommylikestech/SaffronCore/releases/tag/v1.4.1)** · [Release notes and in-place update instructions](docs/VERSION-1.4.1.md) · [Verification](docs/VERIFICATION-1.4.1.md).

This Stable update brings notifications that expand from the Productivity Bar,
swipeable app pages, a cleaner Ask window and coordinated motion. Your original
icons, desktop customization and personal files remain in place.

A complete desktop built on Debian 13 and GNOME 48 for 64-bit Intel and AMD PCs. SaffronCore's signature build brings an original bottom shelf, app library, rounded icons, Orbit wallpaper, desktop cards, local Notes and Tasks, a Productivity Bar, and a personalized frosted sign-in screen. The HarmonyOS-inspired direction uses original SaffronCore code and artwork.

**Use at your own risk. USB/local updates are recommended if OTA is unavailable.** Back up before installation or updating. SaffronCore is provided without warranty. To the extent permitted by law, its authors are not responsible for data loss, boot failure or a bricked device. Read [RISK-NOTICE.txt](RISK-NOTICE.txt).

![SaffronCore 1.4.1 desktop with the compact Productivity Bar](docs/screenshots/1.4.1-desktop.png)

Shown: **1.4.1 live desktop**. [View the screenshot gallery](docs/SCREENSHOTS.md) for Ask, the app library, notifications and customization.

## Minimum specs — 1.4.1

| Component | Requirement |
| --- | --- |
| Processor | 64-bit Intel or AMD (x86-64); 32-bit PCs are unsupported |
| RAM | 3 GiB available to the installer |
| Storage | 25 GiB (about 27 GB) available for installation |
| Installation USB | 8 GB or larger for a fresh installation |

RAM and storage are the current installer thresholds, not a measured minimum
for smooth everyday performance. The installer measures these in GiB.
Reference VM testing used **4 virtual CPU cores and 6 GiB RAM**; physical
hardware compatibility still needs testing. OTA and USB/local updates do not
require a bootable installation USB. See [verification](docs/VERIFICATION-1.4.1.md).

## Install or update

- **Existing SaffronCore:** [update over the air or with the complete USB bundle](docs/VERSION-1.4.1.md). Stable and Testing both offer 1.4.1 to older clients. System and Package updates have separate checks. Your account and personal files stay in place.
- **USB/local fallback — recommended:** download `SaffronCore-1.4.1-USB.zip`, extract every file and run `bash INSTALL-USB.sh`. Open System Update → System updates → Check for updates → Prepare update → Restart & install. No ISO boot is needed. This also migrates older Saffron-branded installations. [Full instructions](docs/recovery/START-HERE.txt).
- **Fresh installation:** download `saffroncore-1.4.1-amd64.iso` and verify `ISO-SHA256SUMS` from the [1.4.1 release](https://github.com/tommylikestech/SaffronCore/releases/tag/v1.4.1). [USB installation and boot instructions](docs/VERSION-1.4.1.md#install-on-a-new-system). Live login: `saffroncore` / `live`. Existing users do not need to reinstall.
- **Password rejected:** [local account recovery](docs/recovery/LOGIN-RECOVERY.txt). Updates never silently reset passwords.

The generic x86-64 system supports Intel and AMD; 32-bit PCs are unsupported. [Name-migration compatibility](docs/NAME-MIGRATION.md) preserves old data and boot paths. Updates read an ordinary signed HTTPS text file and download ordinary files, with no GitHub API. Testing remains separate from Stable. [Hosting details](docs/PRIVATE-OTA.md).

## Everyday features

**Ask SaffronCore** opens with Super+K: a minimal window for apps, filename matches and settings. Explicit Web searches open Bing’s ordinary search page in your browser. Ask does not fetch or redisplay search-engine results. Local typing sends no web requests. File search excludes hidden folders and symlinks and does not read file contents. It is not an AI agent or command executor.

**Home**, pinned by default, is the customization center: appearance, accent colors, clocks, widgets, taskbar order/size/alignment, menu effects, search privacy and Productivity Bar settings. **Focus** has a configurable notification timer. **Spaces** uses real GNOME workspaces; multitasking retains one taskbar.

**Home → Appearance → Typography** changes interface, reading and code fonts.
**Home → Security** reports the firewall, AppArmor, Secure Boot, encryption
and package-list refresh status. Opening a **.deb** shows a compact review
and installation window; installation requires administrator authentication.

**Super+A** opens the app library. Swipe horizontally on a touchpad or touchscreen to change pages; tap outside or press Escape to dismiss. Mouse wheel, page buttons and Page Up/Down also work. **Super+N** opens local Notes and Tasks. Click a track in the **Productivity Bar** for playback controls. Notifications expand from its position and retreat after their timeout. Home can turn this effect off; Do Not Disturb and reduced motion are respected. The bar also supports a bounded, event-driven D-Bus API for app progress/actions. Coordinated control-center and calendar surfaces retain GNOME's working controls. The frosted **Hello, name** sign-in keeps GDM authentication. [Desktop guide](docs/SIGNATURE-DESKTOP.md) · [Developer API](docs/PRODUCTIVITY-BAR.md).

Intel and AMD microcode, Intel media drivers, Mesa graphics, Wi-Fi/audio firmware, PipeWire, compressed RAM swap and SSD TRIM are included. Thermald runs only on supported physical Intel systems. No overclocking or disabled security mitigations. Home startup and memory measurements are in the [1.4.0 verification report](docs/VERIFICATION-1.4.0.md); manufacturer-specific performance claims are not made. Manufacturer-specific editions remain future work.

The corrected 1.4.0 base uses an explicit firmware list. Earlier ISOs were
withdrawn after a documented b43/b43legacy firmware distribution issue.
Existing users' firmware is not removed by OTA. [Details and older-device
limitations](docs/FIRMWARE-DISTRIBUTION.md).

## Boot and firmware policy

SaffronCore includes **no Acer BIOS image** and does not flash firmware. The UEFI installer uses Debian's signed shim/GRUB chain with `grub-install --no-nvram`, preserves existing EFI fallback files, and records Boot-variable hashes before and after installation. It populates the fallback path only when it is empty. GRUB's normal menu remains visible for five seconds. Future Debian GRUB package updates are configured not to rewrite NVRAM or force replacement of the fallback loader.

Preserving another operating system's fallback can mean the existing OS stays first. In that case an existing boot manager or the firmware's file picker must select `EFI/SaffronCore/shimx64.efi`. A second SaffronCore installation gets its own `SaffronCore-<root-UUID>` directory. SaffronCore deliberately does not rearrange BootOrder. The desktop OTA/USB phase preserves the existing GRUB menu and EFI files. Separate Debian package maintenance can update kernels and bootloader files while reasserting the no-NVRAM/no-forced-fallback policy. No BIOS image is flashed.

System Update offers an explicit **Restart into firmware settings** action where UEFI supports it. Software cannot guarantee access to malfunctioning firmware or repair an unknown Acer BIOS problem. The actual Acer Aspire 14 AI has not been physically tested here. [Boot policy and evidence](docs/BOOT-POLICY.md).

## Build and verify

Source for this release is tag `v1.4.1`. Set `VERSION` and `CHANNEL`, run `python3 scripts/sync-version.py`, and keep the product and both packages aligned. To build the two packages without creating an ISO:

```sh
sudo bash scripts/package.sh out/1.4.1/saffroncore-desktop_1.4.1_all.deb
sudo python3 scripts/package-recovery.py out/1.4.1/saffroncore-desktop_1.4.1_all.deb out/1.4.1/saffroncore-recovery-update_1.4.1_all.deb
```

Build as root on a Linux filesystem with Debian live-build, debootstrap/Trixie support, the Debian archive keyring, squashfs-tools, xorriso, isolinux, syslinux-common, grub-pc-bin, grub-efi-amd64-bin, mtools, dosfstools, rsync, librsvg2-bin and Python 3 installed.

```sh
sudo bash scripts/build.sh
```

New recipe outputs are under `out/1.4.1/`: ISO, both Debian packages, SHA256SUMS, package manifest and build log. Set `SAFFRONCORE_BUILD_DIR` to a dedicated Linux directory and `SAFFRONCORE_OUTPUT_DIR` to change destinations. A reused live-build tree must be cleaned before rebuilding changed inputs. Debian's signed archives provide the base; this is a repeatable recipe, not a byte-identical reproducibility claim.

The recovery package contains its complete desktop payload. `scripts/package-update-site.py` assembles `releases.txt` and every referenced package into a portable static hosting ZIP, checking the signature and hashes first. No server has to call GitHub on the client's behalf. OTA feeds are signed with an external Ed25519 private key; only the public key ships in the repository and OS. No credentials belong in source, images or update packages. See [update setup](docs/PRIVATE-OTA.md) and [signature-build verification](docs/VERIFICATION-SIGNATURE.md).

For a package-only maintenance image, `scripts/refresh-live-image.py ORIGINAL.iso DESKTOP.deb UPDATER.deb OUTPUT.iso --workdir EMPTY-LINUX-DIRECTORY` refreshes the trusted existing ISO and replays its hybrid boot layout. Use the full live-build recipe above for Debian base, kernel or package-list changes. Both routes need fresh boot verification; the maintenance script retains its work directory for inspection.

See the [1.4.1 verification report](docs/VERIFICATION-1.4.1.md) for this release’s interaction, installation and OTA checks; earlier performance measurements remain in the [1.4.0 record](docs/VERIFICATION-1.4.0.md). The [Version 1 record](docs/VERIFICATION-SIGNATURE.md) remains available as history. Hardware-specific Wi-Fi, suspend, fingerprint and battery behavior require laptop testing.

Original SaffronCore code and artwork are GPL-3.0-or-later. Debian packages retain their respective licenses. See [LICENSE](LICENSE), [artwork review](docs/ARTWORK-AND-ICONS.md) and [third-party notes](docs/THIRD-PARTY.md). SaffronCore is independent of Debian, GNOME, Acer, Huawei and Apple.

The repository is public. [Publication review and download guidance](docs/PUBLIC-RELEASE.md) cover the history and release-file checks. [Corresponding source archives](docs/CORRESPONDING-SOURCE.md) accompany the ISO binaries.
