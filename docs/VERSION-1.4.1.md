# SaffronCore 1.4.1 — desktop refinement

1.4.1 is a Stable maintenance release built on the 1.4.0 Debian 13 base.

- Notifications expand out of the Productivity Bar and retreat after their native
  timeout. Their actions, urgency, queue and Do Not Disturb behavior remain intact.
  Choose left, center or right positioning, or turn the presentation off in Home.
- The app library supports horizontal touchpad and touchscreen swipes, page
  buttons, mouse wheel and Page Up/Down. Tap outside or press Escape to dismiss.
  Only neighboring pages are kept alive; keyboard focus stays on the active page.
- Ask has a compact search field, category filters, clearer results and a result
  area that expands as needed. Arrow keys scroll the selected result into view;
  pressing Enter during a pending search uses the current query.
- App-library, Productivity Bar and system-menu motion uses short coordinated
  transitions. The system reduced-motion preference remains respected.

Original icons, adjustable Inter typography, customization, the local .deb
installer and security defaults from 1.4.0 remain. Web searches still open only
after explicit submission in the default browser; no inline search-engine feed
has been reintroduced. This release does not change the kernel, Debian package
selection, partitioning code or bootloader policy.

## Update an existing installation

Back up important files first. No ISO boot or disk formatting is required.

1. Open **SaffronCore System Update → System updates**.
2. Check for updates. Stable and Testing both offer this 1.4.1 release to
   older clients. Your selected channel is preserved.
3. Choose **Download & prepare** only when a newer update is shown.
4. Save your work, connect the charger and choose **Restart & install**.

Package updates remain a separate, checked action. Checking does not
install packages or restart the computer. The system updater reads a
signed HTTPS `releases.txt` and ordinary package files; it does not call
GitHub's API. Normal hosting limits still apply.

**USB/local update is recommended if OTA is unavailable.** Download
`SaffronCore-1.4.1-USB.zip` from the release, extract every file, and run
`bash INSTALL-USB.sh` inside the extracted directory. Then use System
updates to prepare and restart. The USB does not need to be bootable.
The bundle includes the complete desktop payload. It also provides the
one-time migration from the older Saffron package names; those old clients
cannot discover newly named packages themselves.

Personal files, accounts, passwords and existing customization remain in
place. This is an in-place Debian package update, not an atomic filesystem
rollback. [Recovery and terminal instructions](recovery/START-HERE.txt).

## Minimum specs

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
require a bootable installation USB. See [verification](VERIFICATION-1.4.1.md).

## Install on a new system

Use `saffroncore-1.4.1-amd64.iso` for a fresh installation on a 64-bit Intel
or AMD PC. Verify its SHA-256 against the release's checksum file, then
write it to an 8 GB or larger USB with a disk-image writer. Writing the
image erases that USB. Live login is `saffroncore` with password `live`;
choose your own account and a password of at least ten characters during
installation.

Review the disk and partition plan before confirming. Erase disk destroys
the selected disk's contents. To keep an existing operating system, use
unallocated space or a carefully reviewed manual layout, and reuse its
EFI System Partition at `/boot/efi` **without formatting it**. Back up the
existing OS first. Encrypted installation also requires the disk passphrase
at boot; losing it prevents access to the encrypted data.

SaffronCore does not flash firmware or rearrange UEFI BootOrder. Existing
EFI loaders and fallback files are preserved. Another OS can consequently
remain first: select SaffronCore through your existing boot manager or
firmware file picker. A second SaffronCore installation uses a separate
`EFI/SaffronCore-<root-UUID>/shimx64.efi` path. [Boot policy](BOOT-POLICY.md).

The corrected image excludes the documented nonredistributable extracted
b43/b43legacy firmware found in earlier ISOs. Existing users' locally
installed firmware is not removed by OTA. Some old wireless adapters need
optional firmware obtained separately. [Firmware details](FIRMWARE-DISTRIBUTION.md).

## Evidence and limitations

[Verification results](VERIFICATION-1.4.1.md) distinguish measured checks
from hardware coverage. Physical Acer firmware access, suspend, Wi-Fi,
fingerprint readers and every dual-boot layout cannot be guaranteed by VM
tests. Stable is a release designation, not a promise of perfect security
or universal compatibility. Use at your own risk, with backups; see the
[risk notice](../RISK-NOTICE.txt).

[Artwork and licensing review](ARTWORK-AND-ICONS.md) ·
[Typography](TYPOGRAPHY.md) · [Security defaults](SECURITY.md) ·
[Corresponding source](CORRESPONDING-SOURCE.md).
