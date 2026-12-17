# SaffronCore 2.2.0 Stable

[Release files](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0) · [Verification](VERIFICATION-2.2.0.md) · [How it’s built](HOW-ITS-BUILT.md) · [Corresponding source](CORRESPONDING-SOURCE.md)

2.2 brings the native Wayland desktop to Stable. It combines the Shelf,
Spaces, App Library, Home, Productivity Bar, sign-in and lock screen in one
session. File Check now handles eligible files up to 1 GiB, review actions
open Security, and Vault can open the unlocked folder. APKs open a visible
installer for review. The cursor theme covers native and XWayland apps.
Applications that draw their own pointers can still override it.

## Before updating

**Make a full restorable backup.** An upgrade from 2.1 replaces GNOME Shell,
GNOME Settings, Software and GDM with SaffronCore’s native desktop and SDDM.
Extensions and some preferences have no native equivalent. A channel change
cannot undo the migration. Use your backup to roll back. Install at your own
risk. Review the [boot policy](BOOT-POLICY.md) and [risk notice](../RISK-NOTICE.txt).

## Upgrade in place

1. Open **Home → SaffronCore updates**, select **Stable**, then **Check for updates**.
   Beta users can also receive the identical 2.2.0 package on Testing. Select
   Stable for future security updates.
2. Confirm **2.2.0**. Choose **Prepare update** and authenticate. Save your
   work and connect power. Cancel before restarting if you change your mind.
3. Choose **Restart & install**. Sign in with your existing password and check
   your files, Notes, pinned apps and preferences. Install Debian security
   updates separately under **Apps & system packages**.

**USB is recommended if OTA is unreliable.** Extract the entire
[USB kit](https://github.com/tommylikestech/SaffronCore/releases/download/v2.2.0/SaffronCore-2.2.0-USB.zip).
Read START-HERE.txt and run `bash INSTALL-USB.sh` in that directory. Check
for updates in Home, then follow steps 2 and 3. No external boot is needed.

## Switch desktop apps

Fresh installs already include the new apps. On an upgraded machine, export
contacts, calendars and other online-account data first. Back up your files
and save your work. The optional switch removes selected GNOME applications,
indexing and sharing services. It does not convert alarms or calendars.
Some tools have no direct replacement. Login, Keyring, authentication
prompts and shared libraries stay installed.

Preview with `sudo saffroncore-switch-apps`. If you use GNOME Console,
first run `sudo apt-get install xfce4-terminal` and open Xfce Terminal.
You need a network connection and administrator access. From Xfce Terminal
or a text console, run `sudo saffroncore-switch-apps --apply`. Review the
plan before typing `SWITCH`. If APT proposes additional removals, stop.
Sign out and back in. To request the removed packages again through APT,
run `sudo saffroncore-switch-apps --restore`. This keeps the new tools and
cannot restore deleted data or an earlier OS release.

## Fresh install

Use an x86-64 Intel or AMD PC with at least 3 GiB available RAM and 25 GiB
available disk space. Verify the signed checksums. Write the
[ISO](https://github.com/tommylikestech/SaffronCore/releases/download/v2.2.0/SaffronCore-2.2.0-x86_64.iso)
to a spare USB drive of at least 8 GB. Boot the live desktop and check your
devices before installing. Confirm the target disk and every partition.
**Erase disk removes everything on the selected disk.** If another OS is
installed, preserve its partitions and existing EFI files. Stop if uncertain.

## Printers

The native Home app has no printer panel. For printer setup, run
`sudo apt update`, then
`sudo apt install --no-install-recommends cups system-config-printer`.
Review the listed changes before continuing. Open Print Settings with
`system-config-printer` and choose **Add**. Your printer may need an
additional driver.

## Optional features

File Check and Vault are off by default. See [Security](SECURITY.md).
To try Android apps, enable Android Apps in Home with administrator approval
and allow at least 5 GiB in /var. Double-click a trusted standalone universal
or x86-64 APK, review the signer and choose **Install & open**. Initial setup
requires an internet connection and can take several minutes. Split APKs,
ARM-only code and apps requiring Google services may fail.

## A note from the maintainer

SaffronCore 2.2 is the last feature update for a while. I need to focus on
school and make room for some things going on in my life. I’m taking an
extended break from operating system development. I hope to be back in
about a month, but please expect a month or two without new features.

I’m keeping the repository open and plan to provide security patches for
a limited time. I don’t have a firm return date or a guaranteed patch
schedule. Please keep installing Debian security updates through Home.
Thank you for using SaffronCore and for telling me what needed fixing.

The signed catalog has a 90-day expiry. The current catalog expires on
17 March 2027 UTC unless renewed or superseded. Clients should reject an
expired feed. Keep the verified USB kit and an independent backup.
