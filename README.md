# SaffronCore — a Linux distribution

SaffronCore is a **Debian-based Linux distribution for x86-64 Intel and AMD PCs**.
It builds on Debian 13 with its own desktop packages, Home, Productivity Bar,
Shelf, Spaces, App Library, Notes and signed system updater. Debian provides the
package and hardware foundation; SaffronCore develops the desktop experience.
APT and native .deb applications remain part of the operating system.

**[Download SaffronCore 2.1.0 Stable](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.1.0)** · [Update guide](docs/VERSION-2.1.0.md) · [Verification](docs/VERIFICATION-2.1.0.md)

**2.2 Beta 3 will be the final beta in the 2.2 series.** It is in development.
Work focuses on opt-in download checks and encrypted storage in Home,
Android app reliability and desktop performance. Beta 3 is not yet on the
Testing channel.

**[2.2 Beta 2 is available on Testing](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0-beta.2).**
Upgrading from 2.1 **removes the GNOME desktop and GDM** and switches to
SaffronCore's native Wayland desktop and SDDM. Stay on Stable to keep GNOME.
Make a full restorable backup before opting in. Changing channels cannot undo
the migration. [Upgrade and test results](docs/VERIFICATION-2.2.0-beta2.md)
· [Native desktop source](https://github.com/tommylikestech/SaffronCore/tree/v2.2.0-beta.2)

Beta 2 adds **Restart and Shut Down** to the Shelf power menu and Control
Center (Super+S), laptop brightness controls, and double-click installers
for .deb files and standalone APKs. Android support is optional.
[Installation guide](docs/BETA-2.2.0-beta2.md)

In a [matched VM test](docs/BENCHMARKS-2.2.0-beta1.md), 2.2 Beta 1 used
**29.6% less RAM at idle** than 2.1.0. Home and Files reopened at about the
same speed. The App Library took longer to appear.

2.1 brings a compact Productivity Bar that expands on hover, optional media artwork
and new clock, greeting and lock-screen controls. New accounts require a password
of at least four characters. Longer unique passphrases give better protection.

Already using 2.1.0 Testing? You have the same build. In **Home → SaffronCore
updates → Channel & update source**, choose **Stable** to stay on the main
release. The original image and About page retain the Testing build label.
Your saved channel controls future updates. The withdrawn 2.0.0 release should
be skipped because of incomplete access to device settings.

SaffronCore 2 brings a redesigned Home and control center, branded password
prompts, integrated Spaces and app-library gestures, and separately maintained
SaffronCore packages. The familiar shelf, original icons and your customization
remain. Existing users can update in place.

A complete desktop built on Debian 13 and GNOME 48 for 64-bit Intel and AMD PCs. SaffronCore's signature build brings an original bottom shelf, app library, rounded icons, Orbit wallpaper, desktop cards, local Notes and Tasks, a Productivity Bar, and a personalized frosted sign-in screen. The HarmonyOS-inspired direction uses original SaffronCore code and artwork.

**Use at your own risk. USB/local updates are recommended if OTA is unavailable.** Back up before installation or updating. SaffronCore is provided without warranty. To the extent permitted by law, its authors are not responsible for data loss, boot failure or a bricked device. Read [RISK-NOTICE.txt](RISK-NOTICE.txt).

![SaffronCore 2.0.1 desktop with the compact Productivity Bar](docs/screenshots/2.0.1-desktop.png)

Shown: **2.0.1 live desktop**. [View the screenshot gallery](docs/SCREENSHOTS.md) for Home, both update pages, the control center, Spaces, the app library and authentication.

## 2.1 Stable and 2.2 Beta 1 performance

| Measurement | 2.1.0 Stable | 2.2 Beta 1 |
| --- | ---: | ---: |
| Idle RAM after sign-in | 1,207 MiB | 850 MiB |
| Idle RAM after opening and closing apps | 1,318.5 MiB | 976.3 MiB |
| Home, repeat launch | 967 ms | 987 ms |
| Files, quick reopen | 261 ms | 260 ms |
| App Library, repeat opening | 91 ms | 264 ms |

These medians came from two copies of the same installation with 4 virtual
CPUs and 6 GiB of RAM each. One received the 2.2 update. Timing measures
when the window or icons appeared. Physical hardware results can differ.
[See first launches, individual samples and test methods](docs/BENCHMARKS-2.2.0-beta1.md).

## Minimum specs — 2.1.0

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
require a bootable installation USB. See [verification](docs/VERIFICATION-2.1.0.md).

## Install or update

- **Already running SaffronCore** — Back up your files. In Home → SaffronCore updates, choose Stable and check for updates. Prepare the offered update, save your work, then choose Restart & install.
- **USB fallback** — Extract all of `SaffronCore-2.1.0-USB-Update.zip` and run `bash INSTALL-USB.sh`. Follow [the supplied instructions](docs/recovery/START-HERE.txt). No ISO boot is required.
- **Fresh installation** — Verify `saffroncore-2.1.0-amd64.iso` using the signed checksums on the [release page](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.1.0). The temporary live login is `saffroncore` / `live`. Review the partition plan before installing. [Boot policy](docs/BOOT-POLICY.md).
- **Password rejected:** [local account recovery](docs/recovery/LOGIN-RECOVERY.txt). Updates never silently reset passwords.

The generic x86-64 system supports Intel and AMD; 32-bit PCs are unsupported. [Name-migration compatibility](docs/NAME-MIGRATION.md) preserves old data and boot paths. Updates read an ordinary signed HTTPS text file and download ordinary files, with no GitHub API. Testing remains separate from Stable. [Hosting details](docs/PRIVATE-OTA.md).

## Everyday features

**Ask SaffronCore** opens with Super+K: a minimal window for apps, filename matches and settings. Explicit Web searches open Bing’s ordinary search page in your browser. Ask does not fetch or redisplay search-engine results. Local typing sends no web requests. File search excludes hidden folders and symlinks and does not read file contents. It is not an AI agent or command executor.

**Home → Device settings** now exposes all 23 installed native settings panels through a searchable directory. The complete device panels open in their own Settings window, retaining their full controls and permission checks.

**Fastfetch** is included with SaffronCore branding. The new cursor is customizable in Home → Appearance → Pointer. Login update checks only notify; they never install or restart. Turn them off in Home → SaffronCore updates.

**Home**, pinned by default, combines the main Settings entry, desktop controls and two update pages in one window: search its pages with Ctrl+F and configure appearance, fonts, widgets, taskbar order, search privacy, Night Light, touchpad preferences, notifications and locking. The redesigned **control center** keeps native hardware controls and adds Focus, widgets and direct shortcuts. **Spaces** combines native workspaces and search with one SaffronCore taskbar. Swipe up with three fingers to enter, down to leave; **Your apps** opens the SaffronCore library.

**Home → Appearance → Typography** changes interface, reading and code fonts.
**Home → Security** reports the firewall, AppArmor, Secure Boot, encryption
and package-list refresh status. Opening a **.deb** shows a compact review
and installation window; installation requires administrator authentication.

**Super+A** opens the app library. Swipe horizontally on a touchpad or touchscreen to change pages; tap outside or press Escape to dismiss. Mouse wheel, page buttons and Page Up/Down also work. **Super+N** opens local Notes and Tasks. Click a track in the **Productivity Bar** for playback controls. Notifications expand from its position and retreat after their timeout. Home can turn this effect off; Do Not Disturb and reduced motion are respected. The bar also supports a bounded, event-driven D-Bus API for app progress/actions. The frosted **Hello, name** sign-in and native administrative prompts carry the SaffronCore logo while keeping the requested action, account, errors and authentication under the native system. [Desktop guide](docs/SIGNATURE-DESKTOP.md) · [Developer API](docs/PRODUCTIVITY-BAR.md).

Intel and AMD microcode, Intel media drivers, Mesa graphics, Wi-Fi/audio firmware, PipeWire, compressed RAM swap and SSD TRIM are included. Thermald runs only on supported physical Intel systems. No overclocking or disabled security mitigations. Earlier Home startup and memory comparisons are in the [2.0.0 verification report](docs/VERIFICATION-2.0.0.md); no new performance improvement is claimed for this patch. Manufacturer-specific editions remain future work.

The corrected 1.4.0 base uses an explicit firmware list. Earlier ISOs were
withdrawn after a documented b43/b43legacy firmware distribution issue.
Existing users' firmware is not removed by OTA. [Details and older-device
limitations](docs/FIRMWARE-DISTRIBUTION.md).

## Boot and firmware policy

SaffronCore includes **no Acer BIOS image** and does not flash firmware. The UEFI installer uses Debian's signed shim/GRUB chain with `grub-install --no-nvram`, preserves existing EFI fallback files, and records Boot-variable hashes before and after installation. It populates the fallback path only when it is empty. GRUB's normal menu remains visible for five seconds. Future Debian GRUB package updates are configured not to rewrite NVRAM or force replacement of the fallback loader.

Preserving another operating system's fallback can mean the existing OS stays first. In that case an existing boot manager or the firmware's file picker must select `EFI/SaffronCore/shimx64.efi`. A second SaffronCore installation gets its own `SaffronCore-<root-UUID>` directory. SaffronCore deliberately does not rearrange BootOrder. The desktop OTA/USB phase preserves the existing GRUB menu and EFI files. Separate Debian package maintenance can update kernels and bootloader files while reasserting the no-NVRAM/no-forced-fallback policy. No BIOS image is flashed.

Home → SaffronCore updates → USB update & recovery offers an explicit **Restart into firmware settings** action where UEFI supports it. Software cannot guarantee access to malfunctioning firmware or repair an unknown Acer BIOS problem. The actual Acer Aspire 14 AI has not been physically tested here. [Boot policy and evidence](docs/BOOT-POLICY.md).

## Build and verify

Source for this release is tag `v2.1.0`. Set `VERSION` and `CHANNEL`, run `python3 scripts/sync-version.py`, and keep all component versions aligned. To build the five desktop packages and complete updater without creating an ISO:

```sh
sudo bash scripts/package.sh out/2.1.0/saffroncore-desktop_2.1.0_all.deb
sudo python3 scripts/package-recovery.py out/2.1.0/saffroncore-desktop_2.1.0_all.deb out/2.1.0/saffroncore-recovery-update_2.1.0_all.deb
```

Build as root on a Linux filesystem with Debian live-build, debootstrap/Trixie support, the Debian archive keyring, squashfs-tools, xorriso, isolinux, syslinux-common, grub-pc-bin, grub-efi-amd64-bin, mtools, dosfstools, rsync, librsvg2-bin, x11-apps (xcursorgen) and Python 3 installed.

```sh
sudo bash scripts/build.sh
```

New recipe outputs are under `out/2.1.0/`: ISO, six Debian packages, SHA256SUMS, package manifest and build log. Set `SAFFRONCORE_BUILD_DIR` to a dedicated Linux directory and `SAFFRONCORE_OUTPUT_DIR` to change destinations. A reused live-build tree must be cleaned before rebuilding changed inputs. Debian's signed archives provide the base; this is a repeatable recipe, not a byte-identical reproducibility claim.

The recovery package contains the desktop integration plus Core, Shell, Home and Notes. [Package ownership and dependencies](docs/PACKAGES.md). `scripts/package-update-site.py` assembles `releases.txt` and every referenced package into a portable static hosting ZIP, checking the signature and hashes first. No server has to call GitHub on the client's behalf. OTA feeds are signed with an external Ed25519 private key; only the public key ships in the repository and OS. No credentials belong in source, images or update packages. See [update setup](docs/PRIVATE-OTA.md) and [signature-build verification](docs/VERIFICATION-SIGNATURE.md).

For a package-only maintenance image, `scripts/refresh-live-image.py ORIGINAL.iso DESKTOP.deb UPDATER.deb OUTPUT.iso --workdir EMPTY-LINUX-DIRECTORY` refreshes the trusted existing ISO and replays its hybrid boot layout. It also installs the updater's verified bundled dependencies (Fastfetch and its library in 2.1.0). Use the full live-build recipe above for other Debian base, kernel or package-list changes. Both routes need fresh boot verification; the maintenance script retains its work directory for inspection.

See the [2.1.0 verification report](docs/VERIFICATION-2.1.0.md) for this release’s interaction, installation and OTA checks; earlier performance measurements remain in the [1.4.0 record](docs/VERIFICATION-1.4.0.md). The [Version 1 record](docs/VERIFICATION-SIGNATURE.md) remains available as history. Hardware-specific Wi-Fi, suspend, fingerprint and battery behavior require laptop testing.

Original SaffronCore code and artwork are GPL-3.0-or-later. Debian packages retain their respective licenses. See [LICENSE](LICENSE), [artwork review](docs/ARTWORK-AND-ICONS.md) and [third-party notes](docs/THIRD-PARTY.md). SaffronCore is independent of Debian, GNOME, Acer, Huawei and Apple.

The repository is public. [Publication review and download guidance](docs/PUBLIC-RELEASE.md) cover the history and release-file checks. [Corresponding source archives](docs/CORRESPONDING-SOURCE.md) accompany the ISO binaries.
