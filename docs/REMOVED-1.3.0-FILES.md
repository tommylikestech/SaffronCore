# Removed SaffronCore 1.3.0 release files

All ten uploaded files from the **v1.3.0 Testing** release have been removed. The package and update bundles were withdrawn first; the remaining screenshots and supporting downloads were removed on **30 November 2026 UTC**. The release page is retained as a withdrawal notice.

Use [SaffronCore 1.3.1](https://github.com/tommylikestech/SaffronCore/releases/tag/v1.3.1). Existing 1.3.0 installations can [update in place](VERSION-1.3.1.md). The current signed update catalog no longer lists 1.3.0.

This is a contents inventory, not a download mirror. The retained local copies of all ten files were checked against the original GitHub asset sizes and SHA-256 digests before inspection. Archives were read without installing packages or executing their scripts. The [complete machine-readable inventory](releases/v1.3.0-removed-assets.json) records each release file's identity and every ZIP/Debian-package member's path, size and SHA-256, or link target where applicable. Nested packages are identified by their hashes rather than recursively expanded.

## Uploaded files

| Removed filename | Size in bytes | Contents |
| --- | ---: | --- |
| `saffroncore-desktop_1.3.0_all.deb` | 500,538 | Debian package containing the SaffronCore desktop applications, GNOME extension, artwork, settings, session migration, installer integration and boot/sign-in branding described below. |
| `saffroncore-recovery-update_1.3.0_all.deb` | 532,666 | Debian package containing System Update, OTA and Debian-package update clients, privileged installation helpers, offline update service, recovery tools and the complete desktop package above. |
| `SaffronCore-1.3.0-USB.zip` | 546,601 | Nine files: the recovery updater package, a local installer script, checksums and six supporting documents. It was an update carrier for an already installed system, not a bootable USB image. |
| `SaffronCore-1.3.0-Static-Updates.zip` | 2,107,813 | Seven files: a signed `releases.txt` catalog, hosting instructions, checksums and four recovery update packages for serving from an ordinary HTTPS host. |
| `SaffronCore-1.3.0-Screenshots.zip` | 3,239,638 | Twenty actual desktop screenshots, a README and checksums. The subjects are listed below. |
| `RELEASE-NOTES.md` | 4,075 | The 1.3.0 feature description, old/new updater workflows, USB fallback, version-number policy, firmware policy and testing limitations. |
| `VERIFICATION.md` | 6,353 | The historical 1.3.0 VM test report: OTA installation, file/account/settings preservation, EFI comparisons, update-state checks, desktop/search/media checks, artifact hashes and limits. It did not claim a new performance benchmark or physical Acer certification. |
| `START-HERE.txt` | 5,226 | Local/USB installation and restart instructions, legacy-name migration, updater commands, OTA and package-update workflows, firmware-settings access, password-recovery references and backup limitations. |
| `RISK-NOTICE.txt` | 1,277 | Experimental-status, backup, no-warranty and liability notices; USB recommendation; OTA and firmware limitations. |
| `SHA256SUMS` | 831 | SHA-256 checksums for the other nine uploaded files. The checksum file's own original digest is recorded in the machine-readable inventory. |

## Desktop package

Both Debian packages used version `1.3.0` and Debian package architecture `all`; their dependencies and intended operating-system environment were Debian 13 / GNOME 48. The package architecture label did not turn this release into a 32-bit OS image.

The desktop package contained:

- **Home and diagnostics:** `welcome.py`, its CSS, `hardware.py`, launchers and desktop entries for customization and system information.
- **Ask and local productivity:** `ask.py`, `compass.py`, `search_core.py` and `notes.py`. Ask supported local app, filename and settings search, plus the then-present explicit Bing RSS/inline-results implementation. Version 1.3.1 replaces that web-results implementation with ordinary browser searches.
- **GNOME desktop extension:** JavaScript modules for the bottom shelf, app library, desktop cards, Focus, greeting, layout, Productivity Bar/media controls, search and coordinated menu surfaces; extension metadata and stylesheet.
- **Appearance assets:** icons, wordmarks, seven SVG wallpaper variants, a boot background, Plymouth theme and GDM defaults.
- **Configuration and integration:** GSettings schema, dconf defaults/profile, autostart entries, release identity, mpv defaults, zram configuration, GRUB defaults, Calamares branding/slides and the SaffronCore bootloader/finalization modules.
- **Maintenance and documentation:** session/name-migration modules, package `preinst`, `postinst` and `postrm` scripts, conffile declarations, copyright/risk notices, desktop/API guides and a Productivity Bar example.

These were desktop and integration files. The package did not contain the Debian base, a Linux kernel image or an Acer BIOS image.

## Updater package

The recovery updater contained:

- `saffroncore-system-update`, the System Update desktop entry, GTK interfaces and an update-result autostart entry.
- `online.py`, `online_app.py`, `package_updates.py` and `update_app.py` for signed-catalog OTA, Debian package maintenance and the checked System/Package update interfaces.
- Privileged online/offline installation helpers, Polkit policy files and `saffroncore-offline-update.service`, including its `system-update.target` link.
- `saffroncore-account-repair` and recovery documentation.
- `payload.json`, `updates.json`, the **public** update-verification key and `saffroncore-desktop.deb`, whose bytes match the separately uploaded desktop package. No update-signing private key was included.
- Package control/conffile metadata, `postinst` and `prerm` scripts, and copyright notices.

## USB bundle: all nine files

```text
saffroncore-recovery-update_1.3.0_all.deb
INSTALL-USB.sh
SHA256SUMS
START-HERE.txt
RISK-NOTICE.txt
LOGIN-RECOVERY.txt
PRIVATE-OTA.md
SIGNATURE-DESKTOP.md
PRODUCTIVITY-BAR.md
```

`INSTALL-USB.sh` provided the local installation entry point. The supporting documents covered setup, risk, local account recovery, static/private OTA hosting, desktop features and the Productivity Bar developer interface. The nested recovery package included the full desktop payload; a separate desktop download was not required.

## Static update bundle: all seven files

```text
releases.txt
README.txt
SHA256SUMS
packages/saffroncore-recovery-update_1.2.10-1_all.deb
packages/saffroncore-recovery-update_1.2.11-1_all.deb
packages/saffroncore-recovery-update_1.2.12-1_all.deb
packages/saffroncore-recovery-update_1.3.0_all.deb
```

The signed catalog used sequence `2026113013`. It listed Testing versions 1.2.10-1, 1.2.12-1 and 1.3.0 as active, and 1.2.11-1 as withdrawn. The bundle retained the withdrawn package to match the catalog's complete file list. It contained no application server, GitHub API proxy, hosting credentials or signing private key. This historical catalog is no longer the current update feed.

## Screenshot bundle

The ZIP contained `README.txt`, `SHA256SUMS` and these twenty PNGs:

```text
1.3.0-app-library.png
1.3.0-appearance-details.png
1.3.0-appearance.png
1.3.0-ask.png
1.3.0-calendar.png
1.3.0-control-center.png
1.3.0-desktop-minimal.png
1.3.0-desktop.png
1.3.0-home.png
1.3.0-media.png
1.3.0-overview.png
1.3.0-package-updates.png
1.3.0-productivity-settings.png
1.3.0-search-files.png
1.3.0-search-settings.png
1.3.0-search-web.png
1.3.0-sign-in.png
1.3.0-system-updates.png
1.3.0-taskbar.png
1.3.0-widgets.png
```

They showed the app library, appearance and customization controls, full/minimal desktops, Home, media controls, multitasking, package/system updates, Ask and filename/web results, sign-in, taskbar and widgets. The web-results image showed the old inline-search behavior, not the 1.3.1 browser-search behavior. Accounts and media used for testing were disposable fixtures.

## Scope of removal

All **uploaded release assets** were removed. Git history, the historical tag and repository source were not rewritten; GitHub may still show automatically generated source ZIP/tar archives for that tag. Those generated archives were not among these ten uploads.

The locally built `saffroncore-1.3.0-amd64.iso` and its `ISO-SHA256SUMS` were never uploaded to the v1.3.0 release, so they are not counted as removed release assets. Local development/download copies were retained. The current ISO and update downloads are available in [v1.3.1](https://github.com/tommylikestech/SaffronCore/releases/tag/v1.3.1).
