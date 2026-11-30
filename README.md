# SaffronCore · Version 1 First Release

**1.1 Testing:** [desktop controls and in-place OTA update instructions](docs/VERSION-1.1.md). The smaller bar hides over apps, widgets can be removed individually, and the taskbar supports rearranging apps and appearance settings. The Version 1 ISO below remains the fresh-install image; 1.1 is a desktop package update.

A complete desktop built on Debian 13 and GNOME 48 for 64-bit Intel and AMD PCs. SaffronCore's signature build brings an original bottom shelf, app library, rounded icons, Orbit wallpaper, desktop cards, local Notes and Tasks, a Productivity Bar, and a personalized frosted sign-in screen. The HarmonyOS-inspired direction uses original SaffronCore code and artwork.

**Experimental. Use at your own risk. USB updates are recommended; OTA updates may not work.** Back up before installation or updating. SaffronCore is provided without warranty. To the extent permitted by law, its authors are not responsible for data loss, boot failure or a bricked device. Read [RISK-NOTICE.txt](RISK-NOTICE.txt).

![SaffronCore 1.1 desktop with the compact Productivity Bar](docs/screenshots/1.1-desktop.png)

Shown: **1.1 Testing**. [View the current screenshot gallery](docs/SCREENSHOTS.md) for customization, multitasking, sign-in and updates.

## Install or update

- **Existing SaffronCore or legacy Saffron:** download `SaffronCore-Version-1-First-Release-USB.zip` and extract every file. Run `bash INSTALL-USB.sh` in that folder on SaffronCore, then open **SaffronCore System Update → Restart & install**. An ordinary USB can carry these files; no ISO boot is needed. [Complete instructions](docs/recovery/START-HERE.txt).
- **Fresh installation:** write `saffroncore-version-1-first-release-amd64.iso` to an 8 GB or larger USB using an ISO imaging tool. This erases that USB. Boot it, try the desktop, then choose **Install SaffronCore**. Review the selected disk and partitions carefully. The live account is `saffroncore`, password `live`; the installed account uses the password you choose.
- **Online updates:** choose **Online updates → Testing** in System Update. One signed HTTPS `releases.txt` lists all releases; Testing and Stable remain separate. The same update button refreshes and upgrades Debian packages, even when SaffronCore is current. The public raw-file URL is preconfigured; **leave the token field empty**. Files are fetched directly from `raw.githubusercontent.com`, with no GitHub API calls. [Setup and testing instructions](docs/PRIVATE-OTA.md).
- **Password rejected:** use the [local account recovery guide](docs/recovery/LOGIN-RECOVERY.txt). Updates never silently reset passwords.

The product is called **SaffronCore Version 1 First Release**. This maintenance build uses internal versions 1.2.10 / 1.2.10-1 to upgrade correctly from earlier previews and tests. The generic `amd64` image supports Intel and AMD x86-64 processors; 32-bit PCs are unsupported.

See [name migration](docs/NAME-MIGRATION.md) for legacy data and boot-path compatibility. Only older Saffron-branded installations need the USB/local migration before using the renamed online feed. Existing SaffronCore installations can update to 1.1 directly through Testing.

## Everyday features

**Ask SaffronCore** opens with Super+K or the SaffronCore panel button. Type a request and choose Search to open it in your default browser using DuckDuckGo. Installed applications and local actions also appear below the web result. Requests are sent only when submitted. It is a browser search launcher, not an AI agent or shell-command executor.

**Home** includes appearance scenes, hardware facts and the power profiles actually available on your machine. **Focus** provides a 25-minute notification pause and restores the previous setting. **Spaces** shows real GNOME workspaces. Super still opens GNOME's overview.

**Super+A** opens the SaffronCore app library. **Super+N** opens local Notes and Tasks. The **Productivity Bar** offers real MPRIS playback controls and a bounded, event-driven D-Bus API for application progress and actions. The frosted **Hello, name** sign-in keeps GDM's real authentication. See [the desktop guide](docs/SIGNATURE-DESKTOP.md) and [developer API](docs/PRODUCTIVITY-BAR.md).

Intel and AMD microcode, Intel media drivers, Mesa graphics, Wi-Fi/audio firmware, PipeWire, compressed RAM swap and SSD TRIM are included. Thermald runs only on supported physical Intel systems. No overclocking or disabled security mitigations; performance gains have not been benchmarked. Manufacturer-specific editions remain future work.

## Boot and firmware policy

SaffronCore includes **no Acer BIOS image** and does not flash firmware. The UEFI installer uses Debian's signed shim/GRUB chain with `grub-install --no-nvram`, preserves existing EFI fallback files, and records Boot-variable hashes before and after installation. It populates the fallback path only when it is empty. GRUB's normal menu remains visible for five seconds. Future Debian GRUB package updates are configured not to rewrite NVRAM or force replacement of the fallback loader.

Preserving another operating system's fallback can mean the existing OS stays first. In that case an existing boot manager or the firmware's file picker must select `EFI/SaffronCore/shimx64.efi`. SaffronCore deliberately does not rearrange BootOrder. The signature USB update preserves the existing GRUB menu and EFI files. Online Debian maintenance can also update kernels and bootloader files while reasserting the no-NVRAM/no-forced-fallback policy. No BIOS image is flashed.

System Update offers an explicit **Restart into firmware settings** action where UEFI supports it. Software cannot guarantee access to malfunctioning firmware or repair an unknown Acer BIOS problem. The actual Acer Aspire 14 AI has not been physically tested here. [Boot policy and evidence](docs/BOOT-POLICY.md).

## Build and verify

For the published Version 1 ISO recipe, use tag `v1.0-first-release`. The current branch contains the 1.1 desktop update. To build its two packages without creating an ISO:

```sh
sudo bash scripts/package.sh out/1.1/saffroncore-desktop_1.2.12_all.deb
sudo python3 scripts/package-recovery.py out/1.1/saffroncore-desktop_1.2.12_all.deb out/1.1/saffroncore-recovery-update_1.2.12-1_all.deb
```

Build as root on a Linux filesystem with Debian live-build, debootstrap/Trixie support, the Debian archive keyring, squashfs-tools, xorriso, isolinux, syslinux-common, grub-pc-bin, grub-efi-amd64-bin, mtools, dosfstools, rsync, librsvg2-bin and Python 3 installed.

```sh
sudo bash scripts/build.sh
```

Outputs are under `out/first-release/`: ISO, both Debian packages, SHA256SUMS, package manifest and build log. Set `SAFFRONCORE_BUILD_DIR` to a dedicated Linux directory and `SAFFRONCORE_OUTPUT_DIR` to change destinations. A reused live-build tree must be cleaned before rebuilding changed inputs. Debian's signed archives provide the base; this is a repeatable recipe, not a byte-identical reproducibility claim.

The recovery package contains its complete desktop payload. `scripts/package-update-site.py` assembles `releases.txt` and every referenced package into a portable static hosting ZIP, checking the signature and hashes first. No server has to call GitHub on the client's behalf. OTA feeds are signed with an external Ed25519 private key; only the public key ships in the repository and OS. No credentials belong in source, images or update packages. See [update setup](docs/PRIVATE-OTA.md) and [signature-build verification](docs/VERIFICATION-SIGNATURE.md).

For a package-only maintenance image, `scripts/refresh-live-image.py ORIGINAL.iso DESKTOP.deb UPDATER.deb OUTPUT.iso --workdir EMPTY-LINUX-DIRECTORY` refreshes the trusted existing ISO and replays its hybrid boot layout. Use the full live-build recipe above for Debian base, kernel or package-list changes. Both routes need fresh boot verification; the maintenance script retains its work directory for inspection.

See the [1.1 verification report](docs/VERIFICATION-1.1-CORE.md) for desktop customization and OTA data-preservation checks. The [Version 1 record](docs/VERIFICATION-SIGNATURE.md) covers the published ISO. Hardware-specific Wi-Fi, suspend, fingerprint and battery behavior require laptop testing.

Original SaffronCore code and artwork are GPL-3.0-or-later. Debian packages retain their respective licenses. See [LICENSE](LICENSE) and [third-party notes](docs/THIRD-PARTY.md). SaffronCore is independent of Debian, Acer and Apple.

The repository is public. [Publication review and download guidance](docs/PUBLIC-RELEASE.md) cover the history and release-file checks. [Corresponding source archives](docs/CORRESPONDING-SOURCE.md) accompany the ISO binaries.
