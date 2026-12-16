# SaffronCore updates

**[2.2 Beta 4 is available on Testing](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0-beta.4).**
Double-click a trusted Android APK, review it and choose **Install & open**.
Open the same file again to launch the installed copy. **Get F-Droid** is an
optional download in Android Apps. Right-click an app in App Library or on
the Shelf to pin it, then drag the icon to change its position.

Upgrading from 2.1 **removes the GNOME desktop and GDM** and switches to
SaffronCore's native Wayland desktop and SDDM. Stay on Stable to keep GNOME.
Make a full restorable backup before opting in. Changing channels cannot undo
the migration. [Upgrade and test results](VERIFICATION-2.2.0-beta4.md)
· [Native desktop source](https://github.com/tommylikestech/SaffronCore/tree/v2.2.0-beta.4)
· [Installation guide](BETA-2.2.0-beta4.md)

**USB/local updates are recommended if OTA is unavailable.** The source repository and GitHub releases are public. Leave the token field empty for the configured feed. Version 1.4.0 was the first Stable release; Stable offers 2.1.0. Testing is for opt-in prereleases. Existing channel preferences are retained. Install the USB/local package once to migrate a legacy Saffron installation to SaffronCore. The old client cannot install the new package identities or read the renamed catalog format. Future checks use the ordinary text-file endpoint. The old signed feed and package bytes remain under `updates/legacy/` solely as historical compatibility evidence; they are not offered by the new feed.

## One text file, no GitHub API

The updater fetches an ordinary HTTPS `releases.txt`. It contains the entire signed release history, including Testing, Stable and withdrawn builds. Each readable tab-separated row gives the channel, increasing release sequence, Debian package version, architecture, byte length, SHA-256, package location and status. A package location can be a direct HTTPS URL or `packages/NAME.deb` relative to the text file, so the same signed directory can move between HTTPS hosts. An Ed25519 signature covers the exact preceding bytes, including catalog sequence and expiry. Do not edit or reformat a signed file. The client downloads the selected `.deb` directly and checks its signature metadata, length, checksum and package identity again as administrator. No GitHub API discovery, asset endpoint or fallback is used; API URLs and redirects are rejected.

Testing and Stable select only their own active releases. The newest Debian version wins, regardless of row ordering. Withdrawn builds stay in history but cannot be selected. Testing is never promoted automatically. Old package versions and previously applied release sequences are rejected. A catalog expires after 90 days; a previously accepted newer catalog cannot be replaced during installation by an older catalog.

An ordinary file host can still impose bandwidth limits or rate limits. Avoiding GitHub's API does not imply unlimited traffic.

## Use it

In 2.0.1, **SaffronCore Home** has two independent update pages. The Updates
shortcut opens Home. The USB updater keeps a standalone window on older
desktops until Home has been upgraded:

1. **SaffronCore updates → Check for updates** reads the signed catalog and verifies the embedded local payload. Keep Stable (the 1.4.0 default) or your saved Testing preference, keep the configured URL and leave the token empty. An install action appears only for a newer release. A prepared update offers **Restart & install** after checking; a current system offers neither installation nor restart.
2. Choose **Download & prepare** for an online build or **Prepare update** for a newer installed USB payload. Administrator authentication is required. Save work, then explicitly choose **Restart & install**. Preparation schedules the update for the next restart, including a restart initiated elsewhere.
3. **Apps & system → Check for updates** refreshes configured APT indexes and simulates the upgrade. It installs nothing. If upgrades exist, choose **Install updates** separately. This page never schedules a SaffronCore update or restarts automatically.

The package action runs strict `apt-get update`, then `apt-get --yes --with-new-pkgs --no-remove upgrade`. It respects holds and local configuration edits, allows new dependencies, and refuses removals. It handles configured Debian repositories, not Flatpak apps or a new Debian major release. Package updates may require a later manual restart. An APT failure is reported; some packages may already have changed during an interrupted installation. There is no transactional disk rollback.

On an older client, use **Online updates → Testing → Update SaffronCore & Debian packages** once to receive the current Testing release. That legacy combined action also updates Debian. After the restart, use the new separate pages in Home. Legacy Saffron-branded systems need the USB/local name-migration package first.

USB is the recommended fallback: extract all of `SaffronCore-2.1.0-USB-Update.zip` and run `bash INSTALL-USB.sh`, then check and prepare its embedded desktop payload on the SaffronCore updates page. No ISO boot or internet connection is needed for that payload. The UI reports online-check failures honestly while still offering a newer local payload. Logs and hardware information are under **USB update & recovery**. Complete or cancel any scheduled offline update before package maintenance.

## Login notifications

Installed sessions check for updates after login by default. This unprivileged check reads the signed release feed and simulates package upgrades against the locally cached APT indexes. It does not refresh indexes, prepare updates, install packages or restart. Notifications offer Review and Later. Disable **Check for updates when I sign in** in Home → SaffronCore updates. Live sessions skip this check.

## Hosting and privacy

The configured file is `https://raw.githubusercontent.com/tommylikestech/SaffronCore/main/updates/releases.txt`. Packages are ordinary files under `updates/packages/` in the same public repository. Both are readable without a token. It does not use the Contents API, Releases API, a proxy that calls those APIs, or release-download redirects. Private access was tested before publication; public access is checked after publication.

The complete static hosting ZIP is an optional mirror/backup. A different private HTTPS server can serve the same directory with bearer authentication. Cross-origin redirects strip credentials, so protected packages should stay on the feed's origin. The maintainer can change `catalog_url` before building, or the tester can enter a different URL in the app. Credentials and private keys must never go in that setting, packages, ISO or repository. Only the public verification key is shipped.

## Publish and promote

Use one increasing semantic version from `VERSION` for the product and all component packages. Run `python3 scripts/sync-version.py` after changing it. The build checks agreement. 1.3.0 supersedes the historical product 1.1 / internal 1.2.12 builds; do not rename old packages or edit old signed rows.

Copy the complete updater into `updates/packages/`, then sign and append its record:

```sh
python3 scripts/sign-update.py PACKAGE.deb updates/releases.txt \
  --history updates/releases.txt --key EXTERNAL-PRIVATE-KEY.pem \
  --url packages/PACKAGE.deb \
  --channel testing --sequence NEXT-INCREASING-NUMBER
```

Omit `--history` only for the first catalog. Preserve all prior rows. Use `--withdraw testing:VERSION` to withdraw a superseded test while appending a release. To promote an approved package, append a **stable** row with a new globally increasing sequence and sign again. Commit the package files and updated release list together, then push the repository. For other HTTPS hosts, publish packages first, then atomically replace `releases.txt`. Test download, installation, restart, login, package updates and failures before promotion. `--renew` refreshes catalog expiry without adding a new release row; it still requires a newer catalog sequence and the external private key.

SaffronCore uses `/etc/system-update`, supported by [systemd's offline update mechanism](https://www.freedesktop.org/software/systemd/man/262/systemd.offline-updates.html), so PackageKit cannot clear its marker by cancelling `/system-update`. It yields to other scheduled offline updaters. GRUB's no-NVRAM/no-forced-fallback settings are reasserted before APT maintenance. Debian can update bootloader files as part of normal package maintenance; this is not a BIOS flash and does not guarantee compatibility with faulty firmware. Actual Acer hardware still requires testing.
