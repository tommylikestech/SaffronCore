# SaffronCore 1.3.1 patch verification

Tested on 29–30 November 2026 in a disposable Debian 13 / GNOME 48 QEMU guest with OVMF Secure Boot. The starting system was installed from the locally built 1.3.0 ISO. This report covers the emergency package update; the installation-image tests are recorded separately in [the ISO guide](ISO-1.3.1.md).

- The actual installed 1.3.0 client fetched signed catalog sequence **2026113014** and the exact 1.3.1 recovery package anonymously over HTTPS from revision `1b5388e`. No GitHub API was used. The subsequent signed catalog **2026113015** removes the superseded 1.3.0 row and selects the same tested 1.3.1 payload; Stable remains empty.
- System-only preparation succeeded with an intentionally broken APT source present, demonstrating that this path does not perform Debian package maintenance. Only the updater package changed during preparation. The test source was removed before reboot.
- Offline installation completed, returned to normal startup and accepted the account's existing password. The desktop and updater both report **1.3.1**. The dpkg audit is clean; replay of the applied update is rejected.
- Five personal files, Notes/tasks, file ownership and permissions, wallpaper, favorites, widget preferences, account UID/GID/home, password-record hash and an edited autostart configuration all matched their pre-update baselines.
- GRUB menu bytes, every EFI file hash and persistent Boot-variable hashes remained unchanged. Secure Boot remained enabled. No formatting or firmware flashing occurred.
- The real Ask submit handler was tested with empty and disabled web searches, encoded Unicode/punctuation queries, successful default-browser dispatch and a browser-launch error. Disabled searches launch nothing; errors keep the window open with a message.
- A real Super+K → Alt+Enter action opened the ordinary Bing search page in Firefox. The Ask window explains that Web opens the browser. RSS transport, XML parsing and inline result display code were removed. Local app/file/settings search remains.
- Four local search/URL tests, five signed-catalog tests, eight updater-state cases, Python/shell syntax checks, strict GSettings schema compilation, version synchronization and package text line-ending checks passed. Both USB and static-host bundles contain their complete file sets and matching checksums.

| Package | SHA-256 |
| --- | --- |
| `saffroncore-desktop_1.3.1_all.deb` | `67a9998cfee4781e806acf40fda79041d1f86877d44edce171e60a4603a1a791` |
| `saffroncore-recovery-update_1.3.1_all.deb` | `cef40edc9e0258a0d387478d5bddeaaf436d87c00c5edae7faf6da3128207c72` |

These are software and VM checks, not legal clearance or physical Acer certification. Browser searches remain subject to the provider's terms. The update is not an atomic filesystem rollback; backups remain necessary. [Risk notice](../RISK-NOTICE.txt).
