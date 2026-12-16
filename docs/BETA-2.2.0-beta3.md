# SaffronCore 2.2 Beta 3 — Final beta

**Testing only** · x86-64 Intel and AMD PCs · Debian 13 · `2.2.0~beta3`

[Release files](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0-beta.3) · [Verification](https://github.com/tommylikestech/SaffronCore/blob/v2.2.0-beta.3/docs/VERIFICATION-2.2.0-beta3.md) · [Security guide](https://github.com/tommylikestech/SaffronCore/blob/v2.2.0-beta.3/docs/SECURITY.md) · [Corresponding sources](https://github.com/tommylikestech/SaffronCore/blob/v2.2.0-beta.3/docs/CORRESPONDING-SOURCE.md)

**Make a full, restorable backup first.** Installing from 2.1 replaces GNOME Shell and GDM with SaffronCore's Wayland desktop and SDDM. Some shared applications, Keyring and libraries remain. Switching channels cannot undo the migration. Stay on [2.1.0 Stable](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.1.0) to keep your current 2.1 desktop.

## What's new

- **File Check** in Home → Security can hold new downloads for a local scan with ClamAV. Install the tools and turn monitoring on separately. Review flagged files and choose whether to keep or delete them. The watcher runs after the file lands in Downloads. Disable automatic opening in your browser. Scans can use about 1 GiB of memory.
- **Vault** in Home → Security creates an encrypted folder. Use a separate passphrase of at least 12 characters and keep a backup. Only files inside the locked vault are protected. Both features start off.
- **Android apps** has improved startup checks, APK signature inspection and a repair option. If startup stalls, close Android apps and choose **Repair Android**. Compatibility graphics uses software rendering. Android remains optional and experimental. It downloads Vanilla Waydroid separately without Google Play services. Check the signer against a trusted source before installing an APK. Some apps require unsupported hardware or services.

## Install or update

1. **Recommended for an existing installation** — Extract the entire [USB ZIP](https://github.com/tommylikestech/SaffronCore/releases/download/v2.2.0-beta.3/SaffronCore-2.2.0-beta3-USB.zip) on the running system. Read START-HERE.txt, run `bash INSTALL-USB.sh` in that folder and open Home → SaffronCore updates. You can do this without booting from USB.
2. **For an online update instead** — Open Home → SaffronCore updates. Choose **Beta** (**Testing** on older builds). If the online check fails, use the USB package above.

With either method, choose **Check for updates** and verify the version. Prepare the update, save your work, connect power and choose **Restart & install**. Once prepared, the update runs at the next restart. Cancel before restarting if you change your mind. Systems already running the private `2.2.0~beta3` build will see no newer version.

For a fresh installation, verify the signed checksums and write the [ISO](https://github.com/tommylikestech/SaffronCore/releases/download/v2.2.0-beta.3/SaffronCore-2.2.0-beta3-x86_64.iso) to a spare USB drive. Review the partition plan before accepting it. Erase disk deletes everything on the selected disk.

Use at your own risk. VM tests cannot certify a specific PC, firmware, dual-boot layout, encrypted installation or APK.
