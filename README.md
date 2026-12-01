> **Installation-image notice (30 November 2026):** Earlier ISO downloads have been withdrawn after a documented Broadcom b43/b43legacy firmware distribution issue was found. See the [release notice](https://github.com/tommylikestech/SaffronCore/releases/tag/v1.3.1) and [Debian documentation](https://wiki.debian.org/bcm43xx). Update packages remain available. The corrected SaffronCore 1.4.0 ISO is in validation; older ISO links below are historical.

# SaffronCore

**[Download 1.3.1 Testing](https://github.com/tommylikestech/SaffronCore/releases/tag/v1.3.1)** · [Release notes and in-place update instructions](docs/VERSION-1.3.1.md). Home customization, a checked two-tab updater, browser web searches and expandable media controls. One version now identifies the product and both packages.

A complete desktop built on Debian 13 and GNOME 48 for 64-bit Intel and AMD PCs. SaffronCore's signature build brings an original bottom shelf, app library, rounded icons, Orbit wallpaper, desktop cards, local Notes and Tasks, a Productivity Bar, and a personalized frosted sign-in screen. The HarmonyOS-inspired direction uses original SaffronCore code and artwork.

**Experimental. Use at your own risk. USB updates are recommended; OTA updates may not work.** Back up before installation or updating. SaffronCore is provided without warranty. To the extent permitted by law, its authors are not responsible for data loss, boot failure or a bricked device. Read [RISK-NOTICE.txt](RISK-NOTICE.txt).

![SaffronCore 1.3.1 desktop with the compact Productivity Bar](docs/screenshots/1.3.1-desktop.png)

Shown: **1.3.1 desktop**, captured after a fresh ISO installation. [View the screenshot gallery](docs/SCREENSHOTS.md) for Home, browser-search controls and desktop features.

## Install or update

- **Existing SaffronCore:** [update over the air or with the complete USB bundle](docs/VERSION-1.3.1.md). The old updater's combined Testing action receives 1.3.1; the new updater separates System and Package updates. Your account and personal files stay in place.
- **USB/local fallback — recommended:** download `SaffronCore-1.3.1-USB.zip`, extract every file and run `bash INSTALL-USB.sh`. Open System Update → System updates → Check for updates → Prepare update → Restart & install. No ISO boot is needed. This also migrates older Saffron-branded installations. [Full instructions](docs/recovery/START-HERE.txt).
- **Fresh installation:** download `saffroncore-1.3.1-amd64.iso` and verify `ISO-SHA256SUMS` from the [1.3.1 release](https://github.com/tommylikestech/SaffronCore/releases/tag/v1.3.1). [USB installation and boot instructions](docs/ISO-1.3.1.md). Live login: `saffroncore` / `live`. Existing users do not need to reinstall.
- **Password rejected:** [local account recovery](docs/recovery/LOGIN-RECOVERY.txt). Updates never silently reset passwords.

The generic x86-64 system supports Intel and AMD; 32-bit PCs are unsupported. [Name-migration compatibility](docs/NAME-MIGRATION.md) preserves old data and boot paths. Updates read an ordinary signed HTTPS text file and download ordinary files, with no GitHub API. Testing remains separate from Stable. [Hosting details](docs/PRIVATE-OTA.md).

## Everyday features

**Ask SaffronCore** opens with Super+K: a minimal window for apps, filename matches and settings. Explicit Web searches open Bing’s ordinary search page in your browser. Ask does not fetch or redisplay search-engine results. Local typing sends no web requests. File search excludes hidden folders and symlinks and does not read file contents. It is not an AI agent or command executor.

**Home**, pinned by default, is the customization center: appearance, accent colors, clocks, widgets, taskbar order/size/alignment, menu effects, search privacy and Productivity Bar settings. **Focus** has a configurable notification timer. **Spaces** uses real GNOME workspaces; multitasking retains one taskbar.

**Super+A** opens the app library. **Super+N** opens local Notes and Tasks. Click a track in the **Productivity Bar** for playback controls. The bar also supports a bounded, event-driven D-Bus API for app progress/actions. Coordinated control-center and calendar surfaces retain GNOME's working controls. The frosted **Hello, name** sign-in keeps GDM authentication. [Desktop guide](docs/SIGNATURE-DESKTOP.md) · [Developer API](docs/PRODUCTIVITY-BAR.md).

Intel and AMD microcode, Intel media drivers, Mesa graphics, Wi-Fi/audio firmware, PipeWire, compressed RAM swap and SSD TRIM are included. Thermald runs only on supported physical Intel systems. No overclocking or disabled security mitigations; performance gains have not been benchmarked. Manufacturer-specific editions remain future work.

## Boot and firmware policy

SaffronCore includes **no Acer BIOS image** and does not flash firmware. The UEFI installer uses Debian's signed shim/GRUB chain with `grub-install --no-nvram`, preserves existing EFI fallback files, and records Boot-variable hashes before and after installation. It populates the fallback path only when it is empty. GRUB's normal menu remains visible for five seconds. Future Debian GRUB package updates are configured not to rewrite NVRAM or force replacement of the fallback loader.

Preserving another operating system's fallback can mean the existing OS stays first. In that case an existing boot manager or the firmware's file picker must select `EFI/SaffronCore/shimx64.efi`. SaffronCore deliberately does not rearrange BootOrder. The signature USB update preserves the existing GRUB menu and EFI files. Online Debian maintenance can also update kernels and bootloader files while reasserting the no-NVRAM/no-forced-fallback policy. No BIOS image is flashed.

System Update offers an explicit **Restart into firmware settings** action where UEFI supports it. Software cannot guarantee access to malfunctioning firmware or repair an unknown Acer BIOS problem. The actual Acer Aspire 14 AI has not been physically tested here. [Boot policy and evidence](docs/BOOT-POLICY.md).

## Build and verify

The [1.3.1 ISO guide](docs/ISO-1.3.1.md) records its maintenance-build inputs and verification. Package source is frozen at tag `v1.3.1`; the original image recipe remains at `v1.0-first-release`. Change `VERSION`, run `python3 scripts/sync-version.py`, and keep the product and both packages aligned. To build its two packages without creating an ISO:

```sh
sudo bash scripts/package.sh out/1.3.1/saffroncore-desktop_1.3.1_all.deb
sudo python3 scripts/package-recovery.py out/1.3.1/saffroncore-desktop_1.3.1_all.deb out/1.3.1/saffroncore-recovery-update_1.3.1_all.deb
```

Build as root on a Linux filesystem with Debian live-build, debootstrap/Trixie support, the Debian archive keyring, squashfs-tools, xorriso, isolinux, syslinux-common, grub-pc-bin, grub-efi-amd64-bin, mtools, dosfstools, rsync, librsvg2-bin and Python 3 installed.

```sh
sudo bash scripts/build.sh
```

New recipe outputs are under `out/1.3.1/`: ISO, both Debian packages, SHA256SUMS, package manifest and build log. Set `SAFFRONCORE_BUILD_DIR` to a dedicated Linux directory and `SAFFRONCORE_OUTPUT_DIR` to change destinations. A reused live-build tree must be cleaned before rebuilding changed inputs. Debian's signed archives provide the base; this is a repeatable recipe, not a byte-identical reproducibility claim.

The recovery package contains its complete desktop payload. `scripts/package-update-site.py` assembles `releases.txt` and every referenced package into a portable static hosting ZIP, checking the signature and hashes first. No server has to call GitHub on the client's behalf. OTA feeds are signed with an external Ed25519 private key; only the public key ships in the repository and OS. No credentials belong in source, images or update packages. See [update setup](docs/PRIVATE-OTA.md) and [signature-build verification](docs/VERIFICATION-SIGNATURE.md).

For a package-only maintenance image, `scripts/refresh-live-image.py ORIGINAL.iso DESKTOP.deb UPDATER.deb OUTPUT.iso --workdir EMPTY-LINUX-DIRECTORY` refreshes the trusted existing ISO and replays its hybrid boot layout. Use the full live-build recipe above for Debian base, kernel or package-list changes. Both routes need fresh boot verification; the maintenance script retains its work directory for inspection.

See the [1.3.1 patch verification report](docs/VERIFICATION-1.3.1.md) for desktop customization and OTA data-preservation checks. The [1.3.1 ISO report](docs/ISO-1.3.1.md) covers the refreshed installation image; the [Version 1 record](docs/VERIFICATION-SIGNATURE.md) remains available for the original image. Hardware-specific Wi-Fi, suspend, fingerprint and battery behavior require laptop testing.

Original SaffronCore code and artwork are GPL-3.0-or-later. Debian packages retain their respective licenses. See [LICENSE](LICENSE) and [third-party notes](docs/THIRD-PARTY.md). SaffronCore is independent of Debian, Acer and Apple.

The repository is public. [Publication review and download guidance](docs/PUBLIC-RELEASE.md) cover the history and release-file checks. [Corresponding source archives](docs/CORRESPONDING-SOURCE.md) accompany the ISO binaries.
