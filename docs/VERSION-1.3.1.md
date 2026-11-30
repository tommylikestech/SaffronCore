# SaffronCore 1.3.1 — Testing

1.3.1 replaces Ask's inline Bing RSS integration with explicit browser searches. Apps, filename matches and settings still appear inside the small Super+K window. Choose Web or press Alt+Enter to open Bing's ordinary search page in your default browser. Ask no longer downloads, parses or redisplays search-engine results. Typing a local query sends no web request; Home → Search can disable browser web searches entirely.

The product, desktop package, updater and installation image use **1.3.1**. Already-published 1.3.0 packages keep their original bytes and version. Superseded 1.3.0 update files were removed from the current repository and update catalog. The catalog offers 1.3.1 in Testing; installed 1.3.0 systems can update directly. Stable remains separate. Other customization, taskbar, media and package-update features from [1.3.0](VERSION-1.3.0.md) remain.

## Update without reinstalling

On **1.3.0**, open **System Update → System updates**, select **Testing** if necessary, and choose **Check for updates**. A verified 1.3.1 update offers **Download & prepare**. Authenticate, wait for preparation, save your work, then choose **Restart & install**. Checking alone does not install or restart anything.

Older clients use **Online updates → Testing → Update SaffronCore & Debian packages**. Leave the token empty. This legacy action also updates Debian packages. After restarting, the new separate System and Package tabs are available.

The updater reads the signed HTTPS `releases.txt` and ordinary package downloads, without GitHub's releases API. SaffronCore system updates preserve your account and personal files; they do not format disks. Back up important data before testing. This is not a transactional disk snapshot.

## USB fallback — recommended

Download `SaffronCore-1.3.1-USB.zip`, extract **all** files, and run `bash INSTALL-USB.sh` on the installed system. Open **System Update → System updates → Check for updates → Prepare update → Restart & install**. This USB only carries files and does not need to boot. The entire desktop payload is included. [Complete instructions](recovery/START-HERE.txt).

## Fresh installation

The [1.3.1 release](https://github.com/tommylikestech/SaffronCore/releases/tag/v1.3.1) includes `saffroncore-1.3.1-amd64.iso` with the corrected desktop and updater for 64-bit Intel and AMD PCs. Verify it using `ISO-SHA256SUMS` before writing it to USB. Live login: `saffroncore` / `live`. BIOS and UEFI Secure Boot installations passed the VM checks. [Installation, checksums and test details](ISO-1.3.1.md). Existing users should use the in-place update above to keep their installation and data.

The existing Debian 13 base, kernel and firmware policy remain unchanged. There is no Acer firmware image or firmware flashing. Physical Acer hardware remains untested. Experimental software: use at your own risk, without warranty. [Risk notice](../RISK-NOTICE.txt).

[Patch verification](VERIFICATION-1.3.1.md). Browser searches are subject to the provider’s terms and privacy policy.
