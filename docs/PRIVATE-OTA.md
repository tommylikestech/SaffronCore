# SaffronCore Version 1 First Release updates

**USB is recommended. Online updates are experimental and may not work.** The source repository and GitHub releases remain private. Install the new USB/local package once to migrate a legacy Saffron installation to SaffronCore. The old client cannot install the new package identities or read the renamed catalog format. Future checks use the new ordinary text-file endpoint. The old signed feed and package bytes are retained under `updates/legacy/` solely as historical compatibility evidence; they are not offered by the new feed. The first SaffronCore build is in Testing; Stable remains empty until owner testing and explicit promotion.

## One text file, no GitHub API

The updater fetches an ordinary HTTPS `releases.txt`. It contains the entire signed release history, including Testing, Stable and withdrawn builds. Each readable tab-separated row gives the channel, increasing release sequence, Debian package version, architecture, byte length, SHA-256, package location and status. A package location can be a direct HTTPS URL or `packages/NAME.deb` relative to the text file, so the same signed directory can move between HTTPS hosts. An Ed25519 signature covers the exact preceding bytes, including catalog sequence and expiry. Do not edit or reformat a signed file. The client downloads the selected `.deb` directly and checks its signature metadata, length, checksum and package identity again as administrator. No GitHub API discovery, asset endpoint or fallback is used; API URLs and redirects are rejected.

Testing and Stable select only their own active releases. The newest Debian version wins, regardless of row ordering. Withdrawn builds stay in history but cannot be selected. Testing is never promoted automatically. Old package versions and previously applied release sequences are rejected. A catalog expires after 90 days; a previously accepted newer catalog cannot be replaced during installation by an older catalog.

An ordinary file host can still impose bandwidth limits or rate limits. Avoiding GitHub's API does not imply unlimited traffic.

## Use it

1. Install the complete `saffroncore-recovery-update_1.2.10-1_all.deb` from the USB bundle, then finish its restart update. It includes every SaffronCore file needed for this update.
2. Open **SaffronCore System Update → Online updates · experimental**. Choose **Testing** for private trials or **Stable** for approved builds.
3. The HTTPS URL is already configured for the private repository's ordinary raw-file host. Enter a GitHub token with read access to `tommylikestech/SaffronCore` (fine-grained permission: **Contents: read** for this repository). The token stays in memory and is sent only to `raw.githubusercontent.com`; it is never saved. See [GitHub's token setup guide](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens). No API endpoint is contacted. A different HTTPS host can still be entered if desired.
4. **Check SaffronCore releases** shows the channel's release history without installing anything.
5. **Update SaffronCore & Debian packages** checks and downloads any newer SaffronCore build, asks for administrator authentication, refreshes APT indexes and upgrades installed Debian packages, then stages SaffronCore's desktop update. Save work and keep power connected. Package updates run now; restart manually afterward to finish a staged SaffronCore update.

The same action updates Debian even when SaffronCore is current. If the release host is unavailable, the error is explicit; **Update Debian packages only** remains available. That action also works before a SaffronCore feed is configured. The updater runs `apt-get update` with strict index-error handling, followed by `apt-get --yes --with-new-pkgs --no-remove upgrade`. It respects package holds, keeps local configuration edits and does not remove packages. Updates requiring removals can remain pending. This updates packages from configured APT sources, not Flatpak applications or a new Debian major release. See [Debian's apt-get manual](https://manpages.debian.org/trixie/apt/apt-get.8.en.html).

Progress and failures are retained in **System Update → View update log**. An APT failure stops SaffronCore restart preparation and reports that some packages may already have changed. There is no transactional disk rollback. Complete or cancel an already scheduled offline update before starting another.

USB installation remains usable without internet and does not run APT upgrades automatically. Its embedded SaffronCore desktop payload installs on restart from the internal drive. No ISO boot or firmware changes are needed.

## Hosting and privacy

The configured file is `https://raw.githubusercontent.com/tommylikestech/SaffronCore/main/updates/releases.txt`. Packages are small ordinary files under `updates/packages/` in the same private repository. The updater fetches those raw files directly using the token in the HTTPS Authorization header. This route was tested with authenticated access to this private repository; anonymous requests cannot read it. It does not use the Contents API, Releases API, a proxy that calls those APIs, or private release download redirects. Nothing has been made public.

The complete static hosting ZIP is an optional mirror/backup. A different private HTTPS server can serve the same directory with bearer authentication. Cross-origin redirects strip credentials, so protected packages should stay on the feed's origin. The maintainer can change `catalog_url` before building, or the tester can enter a different URL in the app. Credentials and private keys must never go in that setting, packages, ISO or repository. Only the public verification key is shipped.

## Publish and promote

Build packages with increasing internal versions; the product remains **SaffronCore Version 1 First Release**. This maintenance build is desktop **1.2.10**, updater **1.2.10-1**. Private test builds may have higher internal numbers.

Copy the complete updater into `updates/packages/`, then sign and append its record:

```sh
python3 scripts/sign-update.py PACKAGE.deb updates/releases.txt \
  --history updates/releases.txt --key EXTERNAL-PRIVATE-KEY.pem \
  --url packages/PACKAGE.deb \
  --channel testing --sequence NEXT-INCREASING-NUMBER
```

Omit `--history` only for the first catalog. Preserve all prior rows. Use `--withdraw testing:VERSION` to withdraw a superseded test while appending a release. To promote an approved package, append a **stable** row with a new globally increasing sequence and sign again. Commit the package files and updated release list together, then push the private repository. For other HTTPS hosts, publish packages first, then atomically replace `releases.txt`. Test download, installation, restart, login, package updates and failures before promotion. `--renew` refreshes catalog expiry without adding a new release row; it still requires a newer catalog sequence and the external private key.

SaffronCore uses `/etc/system-update`, supported by [systemd's offline update mechanism](https://www.freedesktop.org/software/systemd/man/262/systemd.offline-updates.html), so PackageKit cannot clear its marker by cancelling `/system-update`. It yields to other scheduled offline updaters. GRUB's no-NVRAM/no-forced-fallback settings are reasserted before APT maintenance. Debian can update bootloader files as part of normal package maintenance; this is not a BIOS flash and does not guarantee compatibility with faulty firmware. Actual Acer hardware still requires testing.
