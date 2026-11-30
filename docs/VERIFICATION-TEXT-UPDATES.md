# SaffronCore Version 1 — text-file updates

Tested on 2026-11-29. Product version: **1**. Internal desktop/updater versions: **1.2.7 / 1.2.7-1**; the private OTA exercise uses **1.2.8 / 1.2.8-1**. The repository and releases remain private. The preconfigured host is `raw.githubusercontent.com`, serving ordinary repository files with token authentication. Early transport tests also used an isolated loopback HTTPS server. No credential or test certificate ships in the OS.

| Check | Observed result |
| --- | --- |
| Final ISO | The 1.2.7 / 1.2.7-1 image booted in both SeaBIOS and OVMF Secure Boot live sessions. Both passed desktop smoke checks, payload integrity, preconfigured private-host checks and every embedded ISO checksum. |
| Fresh installation | The preceding maintenance image (1.2.5) completed Calamares installation with networking disconnected on an empty virtual disk. It booted from disk with Secure Boot, accepted the chosen password and passed installed-system checks; the final 1.2.7 package was then installed through its actual USB/restart path. The installer and Debian kernel were unchanged between those two maintenance images. |
| Plain text transport | The installed 1.2.7 updater fetched the actual private `updates/releases.txt` and `updates/packages/saffroncore-recovery-update_1.2.8-1_all.deb` from the raw-file host over verified TLS. Signature, size and SHA-256 matched. The credential was supplied on stdin in memory only. No GitHub API endpoint was used. Anonymous access returned HTTP 404; authenticated access returned HTTP 200. |
| Complete history | Nine release records are retained, including withdrawn tests. Every referenced package is present under `updates/packages/` and in the portable hosting ZIP. Testing and Stable select only active builds in their own channel using Debian version ordering. |
| Signature and transport failures | Automated tests rejected modified signatures, expired catalogs, invalid sizes, duplicates, API URLs, insecure redirects, corrupt downloads, oversized responses and missing files. Cross-origin redirects removed bearer credentials. |
| USB bootstrap | Existing BIOS and Secure Boot installations upgraded 1.2.4 → 1.2.5 through actual restart updates. A fresh disk installation then upgraded 1.2.5 → final 1.2.7 through the USB/local package path. No ISO boot was needed for those updates. |
| Real combined update | The privileged path rejected tampered and FIFO inputs, installed the signed 1.2.8 updater, prepared the desktop update and completed an actual offline restart. Replay was rejected afterward; GDM and the package database were healthy. |
| Debian package upgrades | The normal Debian repositories were refreshed. A separately signed disposable APT fixture proved version 1 → 2 upgrade, installation of a new dependency, and preservation of a held package. No dependency removals were allowed. A missing repository Release file stopped the operation before upgrade/restart preparation. |
| Native desktop button | Launched from the active GNOME session, **Update SaffronCore & Debian packages** requested Polkit authentication and upgraded the fixture even with no newer SaffronCore build. The completion message and log were inspected. A QEMU-agent-launched inactive process was correctly denied by Polkit; production permissions were not weakened. |
| Boot integrity | EFI file hashes and persistent Boot-variable hashes stayed unchanged across the USB and combined online updates. GRUB's no-NVRAM/no-forced-fallback settings remained false. This run did not force a new Debian kernel or GRUB package version. |
| Scheduling | Explicit PackageKit cancellation did not remove SaffronCore's `/etc/system-update` marker. The desktop updated on restart and returned to normal startup with no marker left behind. |
| Desktop/account checks | Installed-system and desktop smoke checks passed: chosen account password accepted, locked root, no passwordless sudo, Secure Boot/kernel lockdown, Debian sources, four GNOME extensions, Intel/AMD packages, zram and Focus behavior. |
| Signing maintenance | Appending history, assembling the complete static directory and renewing catalog expiry without adding a release were exercised with the external signing key. |

The APT fixture and native-button tests first ran on intermediate builds 1.2.5/1.2.6; the final 1.2.7/1.2.8 packages keep that installation logic and add the preconfigured authenticated raw-file host. The actual installed-client private download and restart tests were repeated with 1.2.7 → 1.2.8. The earlier [Version One record](VERIFICATION-ONE.md) covers additional unchanged installer, EFI preservation and password-recovery mechanisms. Old GitHub API tests describe the removed transport.

Both ZIPs passed archive integrity, exact file-list and per-file SHA-256 checks. The static bundle includes every package referenced by the signed catalog. Final ISO SHA-256: `f32a2510998ea2bdf4ae8d9456646e277b5813749f9ff752a5712f9b11efa77d`. See the delivered `SHA256SUMS` for all artifacts.

The physical Acer Aspire 14 AI has not been tested. These VM checks cannot guarantee Acer firmware access, Wi-Fi, sleep, fingerprint support or battery behavior. Updates are not atomic disk snapshots. USB remains recommended and online updates remain experimental.

Historical screenshots from the private-host test; see the [current gallery](SCREENSHOTS.md) for the public SaffronCore 1.1 updater.

![Historical test: the update button completed Debian maintenance](screenshots/archive/text-file-updates.png)

![Historical test: the updater with the private raw-file URL preconfigured](screenshots/archive/private-file-updates.png)
