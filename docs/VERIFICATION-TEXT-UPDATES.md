# Saffron Version 1 — text-file updates

Tested on 2026-11-29. Product version: **1**. Internal desktop/updater versions: **1.2.5 / 1.2.5-1**; the private OTA exercise uses **1.2.6 / 1.2.6-1**. The repository and releases remain private. An external HTTPS host is not configured yet; the tests below used an isolated loopback HTTPS file server accessed by disposable QEMU guests. No hosting credential or test certificate ships in the OS.

| Check | Observed result |
| --- | --- |
| Plain text transport | The installed updater fetched `/releases.txt` and `/packages/saffron-recovery-update_1.2.6-1_all.deb` over verified TLS. No GitHub API request was made. Relative package paths allow the same signed site to move to the owner's chosen HTTPS host. |
| Complete history | Seven release records are retained, including withdrawn tests. The portable hosting ZIP contains every referenced package. Testing and Stable select only active builds in their own channel using Debian version ordering. |
| Signature and transport failures | Automated tests rejected modified signatures, expired catalogs, invalid sizes, duplicates, API URLs, insecure redirects, corrupt downloads, oversized responses and missing files. Cross-origin redirects removed bearer credentials. |
| USB bootstrap | An installed Secure Boot system upgraded its updater from 1.2.4-1 to 1.2.5-1, then completed the desktop update through an actual offline restart. No ISO boot was needed. |
| Real combined update | The privileged path rejected tampered and FIFO inputs, installed the signed 1.2.6 updater, prepared the desktop update and completed an actual offline restart. Replay was rejected afterward; GDM and the package database were healthy. |
| Debian package upgrades | The normal Debian repositories were refreshed. A separately signed disposable APT fixture proved version 1 → 2 upgrade, installation of a new dependency, and preservation of a held package. No dependency removals were allowed. A missing repository Release file stopped the operation before upgrade/restart preparation. |
| Native desktop button | Launched from the active GNOME session, **Update Saffron & Debian packages** requested Polkit authentication and upgraded the fixture even with no newer Saffron build. The completion message and log were inspected. A QEMU-agent-launched inactive process was correctly denied by Polkit; production permissions were not weakened. |
| Boot integrity | EFI file hashes and persistent Boot-variable hashes stayed unchanged across the USB and combined online updates. GRUB's no-NVRAM/no-forced-fallback settings remained false. This run did not force a new Debian kernel or GRUB package version. |
| Scheduling | Explicit PackageKit cancellation did not remove Saffron's `/etc/system-update` marker. The desktop updated on restart and returned to normal startup with no marker left behind. |
| Desktop/account checks | Installed-system and desktop smoke checks passed: chosen account password accepted, locked root, no passwordless sudo, Secure Boot/kernel lockdown, Debian sources, four GNOME extensions, Intel/AMD packages, zram and Focus behavior. |
| Signing maintenance | Appending history, assembling the complete static directory and renewing catalog expiry without adding a release were exercised with the external signing key. |

The fresh ISO verification and artifact hashes are recorded with the delivered files. The earlier [Version One record](VERIFICATION-ONE.md) covers the unchanged installer, EFI preservation and password-recovery mechanisms on the preceding image. Old GitHub API tests describe the old transport, which has been removed from the new updater.

The physical Acer Aspire 14 AI has not been tested. These VM checks cannot guarantee Acer firmware access, Wi-Fi, sleep, fingerprint support or battery behavior. Updates are not atomic disk snapshots. USB remains recommended and online updates remain experimental.

![The actual update button completed Debian maintenance while Saffron was current](screenshots/text-file-updates.png)
