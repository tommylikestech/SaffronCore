# SaffronCore 2.2 Beta 4

**Testing only** · Debian 13 · Intel and AMD x86-64 · `2.2.0~beta4`

[Release files](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0-beta.4) · [Test results](https://github.com/tommylikestech/SaffronCore/blob/v2.2.0-beta.4/docs/VERIFICATION-2.2.0-beta4.md) · [Security guide](https://github.com/tommylikestech/SaffronCore/blob/v2.2.0-beta.4/docs/SECURITY.md) · [Corresponding source](https://github.com/tommylikestech/SaffronCore/blob/v2.2.0-beta.4/docs/CORRESPONDING-SOURCE.md)

Beta 4 supersedes Beta 3 to address Android app launches and add direct Shelf editing. [2.1.0 Stable](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.1.0) remains the main release.

## Android apps

1. Open **Home → Device settings → Android apps** to enable Vanilla Waydroid. You need administrator approval, a network connection, and 5 GiB of free space on /var. Android is optional and has no Google Play services.
2. Double-click a trusted standalone x86-64 or universal APK in Files, or choose **Get F-Droid** in Android Apps. Review the package and signer, then choose **Install & open**. The first Android startup can take a couple of minutes.
3. Open the same installed APK again to start it without reinstalling. You can also open it from App Library. The launcher waits for Android to finish preparing apps, and single-window mode keeps Android's permission and installer prompts visible.

F-Droid is a separate, optional download from [f-droid.org](https://f-droid.org/). Give it time to load the catalog. When installing an app, Android may ask to allow F-Droid as a source. If you trust it, choose **Settings → Allow from this source**, go back and confirm the individual app. You can revoke that permission in Android Settings.

If startup stalls, open Android Apps and try **Stop my session**. If necessary, choose **Repair Android** and try compatibility graphics. Repair stops other Android sessions on the device. Split APKs, ARM-only apps and apps that depend on Google services may not work.

## Customize your Shelf

Right-click an app in **App Library** (Super+A) or a running app on the Shelf. Choose **Pin to Shelf**. Drag a pinned icon across another icon and release to save the new order. Right-click a pin to move it left or right or unpin it. Changes use the same favorites as Home.

## Update or install

**Back up first.** Upgrading from 2.1 replaces GNOME Shell and GDM with the native SaffronCore desktop and SDDM. Changing channels does not roll back an installed upgrade.

- **OTA from Beta 3** — Open **Home → SaffronCore updates → Beta** (Testing on older builds). Choose **Check for updates**, confirm Beta 4 and prepare it. Save your work and connect power before choosing **Restart & install**. Cancel before your next restart if you change your mind.
- **Recommended local upgrade** — If OTA is unreliable, extract the entire [USB ZIP](https://github.com/tommylikestech/SaffronCore/releases/download/v2.2.0-beta.4/SaffronCore-2.2.0-beta4-USB.zip), read START-HERE.txt and run `bash INSTALL-USB.sh` in that folder. Check and prepare the update in Home. You do not have to boot from USB.
- **Fresh installation** — Verify the signed checksums before writing the [ISO](https://github.com/tommylikestech/SaffronCore/releases/download/v2.2.0-beta.4/SaffronCore-2.2.0-beta4-x86_64.iso) to a spare USB drive. Review the partition plan carefully.

Use at your own risk. VM tests cannot certify a specific laptop, firmware, dual-boot layout, encrypted installation or Android app.
