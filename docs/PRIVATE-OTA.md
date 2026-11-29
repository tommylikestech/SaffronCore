# Saffron Version 1 updates

**USB is recommended. Online updates are experimental and may not work.** The source repository and GitHub releases remain private. Installing the new USB package once replaces the previous API-based updater; old installed clients cannot change their own transport without this bootstrap update.

## One text file, no GitHub API

The updater fetches an ordinary HTTPS `releases.txt`. It contains the entire signed release history, including Testing, Stable and withdrawn builds. Each readable tab-separated row gives the channel, increasing release sequence, Debian package version, architecture, byte length, SHA-256, package location and status. A package location can be a direct HTTPS URL or `packages/NAME.deb` relative to the text file, so the same signed directory can move between HTTPS hosts. An Ed25519 signature covers the exact preceding bytes, including catalog sequence and expiry. Do not edit or reformat a signed file. The client downloads the selected `.deb` directly and checks its signature metadata, length, checksum and package identity again as administrator. No GitHub API discovery, asset endpoint or fallback is used; API URLs and redirects are rejected.

Testing and Stable select only their own active releases. The newest Debian version wins, regardless of row ordering. Withdrawn builds stay in history but cannot be selected. Testing is never promoted automatically. Old package versions and previously applied release sequences are rejected. A catalog expires after 90 days; a previously accepted newer catalog cannot be replaced during installation by an older catalog.

An ordinary file host can still impose bandwidth limits or rate limits. Avoiding GitHub's API does not imply unlimited traffic.

## Use it

1. Install the complete `saffron-recovery-update_1.2.5-1_all.deb` from the USB bundle, then finish its restart update. It includes every Saffron file needed for this update.
2. Open **Saffron System Update → Online updates · experimental**. Choose **Testing** for private trials or **Stable** for approved builds.
3. Enter the actual HTTPS URL of `releases.txt`. For a private HTTPS host, an optional bearer token stays in memory and is sent only to that origin. Cross-origin redirects strip it; put protected packages on the same origin. A GitHub personal access token is not a substitute for private static hosting.
4. **Check Saffron releases** shows the channel's release history without installing anything.
5. **Update Saffron & Debian packages** checks and downloads any newer Saffron build, asks for administrator authentication, refreshes APT indexes and upgrades installed Debian packages, then stages Saffron's desktop update. Save work and keep power connected. Package updates run now; restart manually afterward to finish a staged Saffron update.

The same action updates Debian even when Saffron is current. If the release host is unavailable, the error is explicit; **Update Debian packages only** remains available. That action also works before a Saffron feed is configured. The updater runs `apt-get update` with strict index-error handling, followed by `apt-get --yes --with-new-pkgs --no-remove upgrade`. It respects package holds, keeps local configuration edits and does not remove packages. Updates requiring removals can remain pending. This updates packages from configured APT sources, not Flatpak applications or a new Debian major release. See [Debian's apt-get manual](https://manpages.debian.org/trixie/apt/apt-get.8.en.html).

Progress and failures are retained in **System Update → View update log**. An APT failure stops Saffron restart preparation and reports that some packages may already have changed. There is no transactional disk rollback. Complete or cancel an already scheduled offline update before starting another.

USB installation remains usable without internet and does not run APT upgrades automatically. Its embedded Saffron desktop payload installs on restart from the internal drive. No ISO boot or firmware changes are needed.

## Hosting and privacy

The shipping feed setting is empty until the owner selects an HTTPS host. This is intentional: private GitHub raw files and private release downloads are not anonymously accessible. Nothing has been made public to bypass that restriction. A private HTTPS server can serve the text file and packages as ordinary files with optional bearer authentication. If the owner explicitly authorizes a public update-only repository or host, the source repository can remain private, but the hosted update artifacts themselves become public.

The maintainer can set `catalog_url` in `packages/saffron-recovery-update/root/usr/share/saffron-recovery-update/updates.json` before building, or the tester can enter it in the app. Credentials and private keys must never go in this setting, packages, ISO or repository. Only the public verification key is shipped.

## Publish and promote

Build packages with increasing internal versions; the product remains **Saffron Version 1**. This maintenance build is desktop **1.2.5**, updater **1.2.5-1**. Private test builds may have higher internal numbers.

Upload the complete updater to its final ordinary HTTPS location, then sign and append its record:

```sh
python3 scripts/sign-update.py PACKAGE.deb releases.txt \
  --history PREVIOUS-releases.txt --key EXTERNAL-PRIVATE-KEY.pem \
  --url https://YOUR-HOST/packages/PACKAGE.deb \
  --channel testing --sequence NEXT-INCREASING-NUMBER
```

Omit `--history` only for the first catalog. Preserve all prior rows. Use `--withdraw testing:VERSION` to withdraw a superseded test while appending a release. To promote an approved package, append a **stable** row with a new globally increasing sequence and sign again. Publish packages first, then atomically replace `releases.txt`. Test download, installation, restart, login, package updates and failures before promotion. `--renew` refreshes catalog expiry without adding a new release row; it still requires a newer catalog sequence and the external private key.

Saffron uses `/etc/system-update`, supported by [systemd's offline update mechanism](https://www.freedesktop.org/software/systemd/man/262/systemd.offline-updates.html), so PackageKit cannot clear its marker by cancelling `/system-update`. It yields to other scheduled offline updaters. GRUB's no-NVRAM/no-forced-fallback settings are reasserted before APT maintenance. Debian can update bootloader files as part of normal package maintenance; this is not a BIOS flash and does not guarantee compatibility with faulty firmware. Actual Acer hardware still requires testing.
