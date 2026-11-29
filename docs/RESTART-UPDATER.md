# SaffronCore restart updater

`saffroncore-recovery-update_1.1.0-1_all.deb` is a self-contained add-on for installed SaffronCore 1.0/1.1 on Debian 13 amd64. It contains the existing verified desktop 1.1.0 package, a GTK/libadwaita app, a privileged fixed-payload helper, a systemd offline-update unit, a local account password-reset helper, and recovery instructions. Installing the package does not reboot or reset passwords. The user explicitly chooses **Restart & install**, or runs `sudo saffroncore-system-update --restart`.

## Boot and recovery behavior

Preparation validates the payload hash, identity, architecture, version, disk space and a SaffronCore-only dependency plan, copies the payload into `/var/lib/saffroncore-offline-update/pending`, and creates `/system-update` pointing there. The installer uses the existing bootloader and kernel; it does not write EFI boot entries, change firmware settings, require a bootable USB or replace GRUB. This follows the [systemd offline-update protocol](https://www.freedesktop.org/software/systemd/man/latest/systemd.offline-updates.html).

The packaged `system-update.target.wants` link starts the service after `sysinit.target`. It ignores another updater's marker. For its own marker, it removes it before installing, revalidates the payload and dependency plan, saves existing SaffronCore configuration under `/var/backups/saffroncore/`, and installs the local package using dpkg with dependency enforcement, `--force-confold` and `--force-confmiss`. File/version checks precede a successful result. It writes persistent status and a private log, then requests normal reboot on success or failure. `FailureAction=reboot` covers unexpected service failure. An interrupted run is recognized by its recorded boot ID when the next session reads status.

This is not a filesystem snapshot or an atomic rollback. Existing Debian dependencies must be available; unrelated package repairs stop preflight. Only SaffronCore's desktop payload is installed. No firmware image, kernel upgrade or vendor performance claim is included.

## Authentication and firmware

The UI uses a fixed-path Polkit action requiring administrator authentication. Non-root callers cannot stage, cancel, install, read the private update log or request firmware restart through the helper. The hardware report and public result require no elevation. The report reads model, BIOS version, kernel and firmware capability; it excludes device serial numbers.

Firmware access uses [`systemctl reboot --firmware-setup`](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html#--firmware-setup). It depends on UEFI support, and refuses to mix with an already scheduled offline update. Acer documents [F2 for notebook setup](https://community.acer.com/en/en/kb/articles/86-how-to-enter-the-bios-setup) and that [F12 boot-menu availability is a separate firmware setting](https://community.acer.com/en/en/kb/articles/563-why-cant-i-get-the-f12-boot-menu-to-work-on-my-notebook-or-netbook). An Aspire 14 AI marketing name and Core Ultra 7 processor do not establish a specific BIOS image. Hardware-specific firmware repair requires the exact model/version and observed failure.

`saffroncore-account-repair USER` runs the standard interactive [passwd](https://manpages.debian.org/trixie/passwd/passwd.1.en.html), then clears account expiration/inactivity with [chage](https://manpages.debian.org/trixie/passwd/chage.1.en.html). It refuses root/service accounts and does not collect passwords, change passwords during an update, remove home data, modify PAM or enable passwordless login. The separate recovery guide covers a one-boot `init=/bin/bash` edit to the installed kernel when no administrator login works. Disk encryption still requires its unlock secret.

## Build

```sh
python3 scripts/package-recovery.py \
  out/1.1/saffroncore-desktop_1.1.0_all.deb \
  out/recovery/saffroncore-recovery-update_1.1.0-1_all.deb
```

The builder checks the exact payload name/version/architecture, embeds a SHA-256 manifest, normalizes permissions, packages the service link and emits the .deb checksum. Source is in `packages/saffroncore-recovery-update/`. Tests under `tests/offline-update.sh` deliberately modify disposable VMs and must never run on a real laptop.

## Restart update verification — November 22, 2026

Tests used disposable overlays of the preserved installed BIOS SaffronCore 1.0 and UEFI SaffronCore 1.1 disks. The UEFI test retained the existing installation's signed-shim boot entry and Secure Boot variables; a blank firmware variable store is not equivalent to an existing laptop installation. Both virtual NICs were disconnected before installing/preparing the package.

- Installing the .deb did not schedule a reboot. Unit syntax and desktop launcher validation passed.
- Unprivileged preparation was rejected. A simulated PackageKit-owned `/system-update` marker was retained and the SaffronCore preparation refused. Prepare/cancel/prepare worked without altering the desktop package before restart.
- The original transferred .deb was deleted before reboot. Both machines installed from the internal staging directory and automatically restarted normally. BIOS upgraded 1.0.0 to 1.1.0; UEFI refreshed 1.1.0 with Secure Boot enabled.
- A deliberately missing Home application was restored. An edited autostart configuration remained edited. Release markers, package version/state, absence of the update marker, a different post-update boot ID and the clean package database passed checks.
- Corrupting the staged payload before reboot produced a saved failure, returned to the normal login screen and did not loop into update mode. The native app displayed the failure on login.
- Clicking the actual app's **Restart & install**, authenticating through its Polkit dialog and letting both restarts complete passed. This also replaced the deliberately corrupted staging copy with the verified packaged payload.

Evidence: `out/recovery/qa/`, including `bios-verify.log`, `uefi-verify.log`, `failure-verify.log`, `gui-restart-verify.log`, the offline logs and UI captures.

## Password recovery verification

The UEFI test account was deliberately locked and expired. A one-time test GRUB entry booted the installed signed kernel with `rw init=/bin/bash`; no ISO was attached. The documented remount, interactive `passwd`, `chage`, `sync` and `exec /sbin/init` sequence worked. Login using the new test password reached the desktop, all desktop smoke checks passed and the root account stayed locked.

The packaged `saffroncore-account-repair` helper was separately exercised on a disposable locked/expired local account. It refused the root account, accepted the test human account, reset it through `passwd`, cleared expiration and permitted a real PAM `su` login from an unprivileged account. The test fixture was removed afterward. No user passwords were collected; only artificial VM credentials were used.

## Firmware access verification

The read-only hardware report returned the virtual model, BIOS version, boot mode and firmware-setup capability without serial numbers. On the UEFI VM, `saffroncore-system-update --firmware` actually restarted into the firmware setup screen. This verifies the OS request mechanism, not the user's Acer firmware. The exact Acer model, BIOS version and response to the firmware restart command remain unknown. No firmware image was downloaded or flashed.

ShellCheck and Python compilation passed. The complete copied .deb in Windows Downloads was verified against its SHA-256 sidecar. These results do not assert that the physical laptop has been updated or its firmware repaired remotely.
