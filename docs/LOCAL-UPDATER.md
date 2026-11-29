# Local SaffronCore update bundles

`out/updates/SaffronCore-1.1-Repair.zip` contains a complete folder with the SaffronCore desktop package, installer, launcher, compatibility check, diagnostic tool, package inventory, checksums, instructions and license. `INSTALL.sh` verifies all eight other files and starts repair mode. It works when called using `sh` or `bash`, without executable permissions or a fixed current directory. The package is copied into a readable temporary directory before APT uses it, so a private home folder or USB path is supported.

`out/updates/saffroncore-update-1.1.run` is the standalone form. It embeds the same `saffroncore-desktop_1.1.0_all.deb` as a Base64 payload. Both forms verify the package's SHA-256 before elevation and share one installer template. The adjacent `.sha256` files cover each archive/standalone file. These are local integrity checks; public distribution/signing remains part of the future update design.

The editable launcher is `scripts/update-local.sh.in`. Generate a bundle on Linux with:

```sh
python3 scripts/make-update.py \
  out/1.1/saffroncore-desktop_1.1.0_all.deb \
  out/updates/saffroncore-update-1.1.run \
  --bundle out/updates/SaffronCore-1.1-Repair
```

The builder validates the package name, architecture and version, embeds its checksum and bytes, runs Bash syntax validation, and writes checksums. The installer requires amd64 SaffronCore, Debian 13 and GNOME 48. Repair mode accepts an interrupted SaffronCore package, including Debian identity left by an unfinished postinst; other pending package operations still stop the update. It rejects live sessions, newer SaffronCore versions, corrupt payloads and dependency plans involving other package changes. `--check` runs validation and an APT simulation without elevation or installation.

The install step uses APT's local-file support and `--no-remove`, with `--force-confold` passed to dpkg to retain modified configuration. APT can wait up to 120 seconds for the dpkg lock. The final command intentionally omits `--no-download`: Debian 13's APT failed to resolve the local package's absolute filename with that option in the VM test. The validated transaction contains only the bundled package; successful offline operation was tested with the virtual NIC disconnected. See the maintained [APT manual](https://manpages.debian.org/trixie/apt/apt-get.8.en.html) and [dpkg configuration-file options](https://manpages.debian.org/trixie/dpkg/dpkg.1.en.html).

For an interrupted SaffronCore package only, repair uses `dpkg --install` on the verified local package after the same APT dependency simulation. This avoids a separately reproduced APT 3 failure (`No file name for saffroncore-desktop:amd64`) when reinstalling an unpacked package of the same version. Dependency enforcement remains enabled. An occupied dpkg lock stops this recovery path with an explicit error; it does not delete locks or kill package managers.

Before installation, a private directory under `/var/backups/saffroncore/` receives SaffronCore's current system configuration, the prior version, the package plan and the installation log. It is a configuration backup, not a disk snapshot. User dconf preferences are never reset. Repair mode adds dpkg's `--force-confmiss` only to this SaffronCore-only transaction to restore missing configuration; `--force-confold` preserves existing edits. The final package verification rejects missing files or changed non-configuration content. The image-level `/etc/saffroncore-release` marker is updated atomically. Success requires the expected package state, version and file verification. No forced session restart occurs.

Logs now begin before compatibility and dependency checks. The non-root run writes a private log in the user's home directory; root uses `/var/tmp`. `DIAGNOSE.sh` is independent of the installer, requires no elevation and reads OS identity, package versions/states, file verification, disk space and extension settings. It does not read personal documents or send anything over the network.

## Verification — November 22, 2026

The test used a new QEMU overlay backed by the preserved SaffronCore 1.0 BIOS installation. The original disk was not changed. Its virtual network adapter was disconnected before validation and installation.

- Non-root `--check` passed and left version 1.0.0 installed.
- A deliberately corrupted payload was rejected before package changes or backup creation.
- An unsupported Ubuntu host was rejected.
- The real terminal path prompted for the test user's sudo password and upgraded 1.0.0 to 1.1.0 offline.
- A deliberately edited autostart configuration was retained and backed up; unmodified desktop defaults were updated.
- The test user's clock preference survived. Both OS version markers report the new version.
- The package database was clean after installation; the private configuration backup and log were verified.
- Running the bundle again on 1.1.0 completed successfully as a package refresh, still offline.
- After logout/login, the refreshed shell passed the desktop smoke checks and Compass opened with Super + K; the original clock preference remained visible.

Evidence is in `out/updates/qa/`. The disposable-VM preparation and assertions are in `tests/updater-prepare.sh` and `tests/updater-verify.sh`. The standard desktop smoke test checks the refreshed graphical session after logout/login.

## Repair-kit verification — November 22, 2026

A fresh overlay of the preserved installed 1.0 disk was used with its NIC disconnected. The actual ZIP was transferred into the guest and extracted into a path containing spaces. Shell executable bits were removed to reproduce copying through storage that does not preserve Unix permissions.

- Non-root `sh CHECK.sh` passed. Removing or corrupting the included `.deb` stopped the launcher before installation or backup creation.
- After deleting `/etc/dconf/profile/user` and `/usr/share/saffroncore/welcome.py`, typing `bash INSTALL.sh` in the graphical terminal and entering the test user's sudo password upgraded 1.0.0 to 1.1.0 and restored both files.
- A deliberately edited autostart configuration, a personal clock preference, the private backup, release markers and clean dpkg state all passed verification.
- An interrupted same-version install was reproduced with `dpkg --unpack`, leaving the package unpacked and the OS identity set to Debian. APT's reinstall failed with `No file name`. The corrected recovery path succeeded from the final kit, restored the SaffronCore identity and left no pending packages.
- Running the final kit again on configured 1.1.0 succeeded offline. The final standalone file also passed its non-root compatibility check; the Ubuntu host was rejected.
- After logout/login, all desktop smoke checks passed and the updated Compass rendered. The virtual network interface remained disconnected.
- ShellCheck and Bash syntax checks passed. ZIP contents and the copied Windows download were checked against their SHA-256 manifests.

Evidence is in `out/updates/qa-repair/`; `retry.log` records the reproduced failure and `retry-fixed.log` records the successful fix. `tests/repair-bundle.sh` deliberately modifies its disposable VM and must never be run on a real laptop. No claim is made that the user's laptop has been repaired remotely; its error/report is still needed to identify any remaining machine-specific failure.
