# Saffron · Version 1

A quiet, minimalist desktop built on Debian 13 and GNOME 48 for 64-bit Intel and AMD PCs. Original Paper, Cloud and Night scenes, rounded native controls, frosted shell surfaces, a compact dock and an uncluttered Home app give Saffron its own identity.

**Experimental. Use at your own risk. USB updates are recommended; OTA updates may not work.** Back up before installation or updating. Saffron is provided without warranty. To the extent permitted by law, its authors are not responsible for data loss, boot failure or a bricked device. Read [RISK-NOTICE.txt](RISK-NOTICE.txt).

![Saffron Home in the final live image](docs/screenshots/home.png)

## Install or update

- **Existing Saffron:** download `Saffron-Version-One-USB.zip` and extract every file. It contains the complete updater and guides. Copy `saffron-recovery-update_1.2.7-1_all.deb` to the laptop's Downloads folder, then run `sudo dpkg -i ~/Downloads/saffron-recovery-update_1.2.7-1_all.deb`. Open **Saffron System Update → Restart & install**. An ordinary USB can carry these files; no ISO boot is needed. [Complete instructions](docs/recovery/START-HERE.txt).
- **Fresh installation:** write `saffron-one-generic-amd64.iso` to an 8 GB or larger USB using an ISO imaging tool. This erases that USB. Boot it, try the desktop, then choose **Install Saffron**. Review the selected disk and partitions carefully. The live account is `saffron`, password `live`; the installed account uses the password you choose.
- **Online updates:** choose **Online updates → Testing** in System Update. One signed HTTPS `releases.txt` lists all releases; Testing and Stable remain separate. The same update button refreshes and upgrades Debian packages, even when Saffron is current. The private raw-file URL is preconfigured; enter a GitHub token with repository Contents read access. Files are fetched directly from `raw.githubusercontent.com`, with no GitHub API calls. [Setup and testing instructions](docs/PRIVATE-OTA.md).
- **Password rejected:** use the [local account recovery guide](docs/recovery/LOGIN-RECOVERY.txt). Updates never silently reset passwords.

The product is called **Saffron Version 1**. This maintenance build uses internal versions 1.2.7 / 1.2.7-1 to upgrade correctly from earlier previews and tests. The generic `amd64` image supports Intel and AMD x86-64 processors; 32-bit PCs are unsupported.

## Everyday features

**Ask Safron** opens with Super+K or the Saffron panel button. Type a request and choose Search to open it in your default browser using DuckDuckGo. Installed applications and local actions also appear below the web result. Requests are sent only when submitted. It is a browser search launcher, not an AI agent or shell-command executor.

**Home** includes appearance scenes, hardware facts and the power profiles actually available on your machine. **Focus** provides a 25-minute notification pause and restores the previous setting. **Spaces** shows real GNOME workspaces. Super still opens GNOME's overview.

Intel and AMD microcode, Intel media drivers, Mesa graphics, Wi-Fi/audio firmware, PipeWire, compressed RAM swap and SSD TRIM are included. Thermald runs only on supported physical Intel systems. No overclocking or disabled security mitigations; performance gains have not been benchmarked. Manufacturer-specific editions remain future work.

## Boot and firmware policy

Saffron includes **no Acer BIOS image** and does not flash firmware. The UEFI installer uses Debian's signed shim/GRUB chain with `grub-install --no-nvram`, preserves existing EFI fallback files, and records Boot-variable hashes before and after installation. It populates the fallback path only when it is empty. GRUB's normal menu remains visible for five seconds. Future Debian GRUB package updates are configured not to rewrite NVRAM or force replacement of the fallback loader.

Preserving another operating system's fallback can mean the existing OS stays first. In that case an existing boot manager or the firmware's file picker must select `EFI/Saffron/shimx64.efi`. Saffron deliberately does not rearrange BootOrder. The USB payload updates the desktop and GRUB menu. Online Debian maintenance can also update kernels and bootloader files while reasserting the no-NVRAM/no-forced-fallback policy. No BIOS image is flashed.

System Update offers an explicit **Restart into firmware settings** action where UEFI supports it. Software cannot guarantee access to malfunctioning firmware or repair an unknown Acer BIOS problem. The actual Acer Aspire 14 AI has not been physically tested here. [Boot policy and evidence](docs/BOOT-POLICY.md).

## Build and verify

Build as root on a Linux filesystem with Debian live-build, debootstrap/Trixie support, the Debian archive keyring, squashfs-tools, xorriso, isolinux, syslinux-common, grub-pc-bin, grub-efi-amd64-bin, mtools, dosfstools, rsync, librsvg2-bin and Python 3 installed.

```sh
sudo bash scripts/build.sh
```

Outputs are under `out/one/`: ISO, both Debian packages, SHA256SUMS, package manifest and build log. Set `SAFFRON_BUILD_DIR` to a dedicated Linux directory and `SAFFRON_OUTPUT_DIR` to change destinations. A reused live-build tree must be cleaned before rebuilding changed inputs. Debian's signed archives provide the base; this is a repeatable recipe, not a byte-identical reproducibility claim.

The recovery package contains its complete desktop payload. `scripts/package-update-site.py` assembles `releases.txt` and every referenced package into a portable static hosting ZIP, checking the signature and hashes first. No server has to call GitHub on the client's behalf. OTA feeds are signed with an external Ed25519 private key; only the public key ships in the repository and OS. No credentials belong in source, images or update packages. See [update setup](docs/PRIVATE-OTA.md) and [current verification](docs/VERIFICATION-TEXT-UPDATES.md).

For a package-only maintenance image, `scripts/refresh-live-image.py ORIGINAL.iso DESKTOP.deb UPDATER.deb OUTPUT.iso --workdir EMPTY-LINUX-DIRECTORY` refreshes the trusted existing ISO and replays its hybrid boot layout. Use the full live-build recipe above for Debian base, kernel or package-list changes. Both routes need fresh boot verification; the maintenance script retains its work directory for inspection.

Earlier verification documents describe earlier preview releases. Only checks explicitly recorded in the Version One record apply to this build. Hardware-specific Wi-Fi, suspend, fingerprint and battery behavior require laptop testing.

Original Saffron code and artwork are GPL-3.0-or-later. Debian packages retain their respective licenses. See [LICENSE](LICENSE) and [third-party notes](docs/THIRD-PARTY.md). Saffron is independent of Debian, Acer and Apple.
