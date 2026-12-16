# Public release review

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

## Current release — 2.1.0 Stable

[2.1.0 Stable](VERSION-2.1.0.md) is the recommended release. [Verification and
promotion details](VERIFICATION-2.1.0.md) distinguish the original media checks
from the new update test. Leave the token blank for the signed public text feed.
2.0.0 remains withdrawn for incomplete device settings. Older withdrawn ISO
history is in the [firmware distribution record](FIRMWARE-DISTRIBUTION.md).

## Release acceptance

Before publishing a release, freeze the package bytes and test those artifacts:

- Check every shipped device panel is reachable from Home, including users,
  passwords, printers, network, accessibility and privacy. Exercise search,
  empty results, navigation and the smallest supported window size.
- Exercise update states: no update, newer release, offline/local package,
  failed check, prepare, cancel and explicit restart. Check that login notices
  never install or restart, and that their actions work after the sender exits.
- Upgrade a disposable installed system, then log in and verify personal data,
  preferences, account state, package dependencies and boot entries. Simulate
  the next updater package to catch dependencies that would prevent upgrades.
- Boot the final ISO in UEFI with Secure Boot and legacy BIOS, verify its media
  checksums, and complete a fresh installation. Record hardware and dual-boot
  limits explicitly; an unchanged component's earlier results are historical.
- Inspect the real desktop, notification history and default applications.
  Add a regression check for each fixed failure. Synchronize versions and
  packaged instructions before rebuilding; any changed payload needs retesting.
- Audit package ownership, embedded dependencies, source coverage, private-data
  exposure and image contents. Compare uploaded bytes with the signed local
  manifest, then verify anonymous update downloads before declaring completion.

These checks reduce avoidable release failures. They do not certify every
computer or replace physical hardware testing.

## Historical visibility review — 29 November 2026

SaffronCore's repository, Git history, releases and Testing catalog were made public. A Testing channel is a release-selection boundary, not an access-control boundary. Stable was empty at that time. The 1.1 desktop update was developed and tested separately before it was offered through the catalog.

**1.3.1 update:** the current update and browser-search workflow is recorded in [1.3.1 verification](VERIFICATION-1.3.1.md). Superseded 1.3.0 update files were removed from the current repository and catalog, and all ten uploaded v1.3.0 release assets were removed. The [removed-file inventory](REMOVED-1.3.0-FILES.md) documents their contents, sizes and hashes. Installed 1.3.0 systems can update directly to 1.3.1. The publication review below describes the original visibility change; use the [current upgrade guide](VERSION-1.3.1.md) for today’s controls. Historical Git commits and tags have not been rewritten.

## Historical Version 1 update controls

For SaffronCore Version 1, open System Update → Online updates, select Testing and **leave the token field empty**. The configured `raw.githubusercontent.com` URL serves the signed `releases.txt` and its packages anonymously. The updater does not query GitHub's API. The update action also upgrades Debian packages, then stages any newer SaffronCore desktop package for installation on restart. This does not format disks, recreate users or erase home directories. Save work and maintain a personal backup; installation is not a transactional filesystem rollback.

Legacy Saffron installations need the SaffronCore USB/local migration once before they can read the renamed feed. USB remains the recommended fallback and does not require booting another ISO. Version 1's bundled documents predate publication and may refer to private hosting or a token; the public feed no longer needs one. Private mirrors still support optional bearer tokens.

## Review scope

- Scanned all 410 reachable Git blobs, commit/tag metadata and 46 downloaded release metadata/package/archive files for credential patterns, embedded private keys, authenticated URLs and local personal paths. Package/archive contents were inspected recursively. The only two matches were the deliberate `example.test` credential-URL rejection fixture in two versions of a test file; no real credential was found.
- Checked commit authors use GitHub noreply addresses. There were no Actions runs/logs or issue conversations to expose. Reviewed the update screenshots; token fields are empty and displayed test addresses belong to disposable VM fixtures.
- Matched all three published ISO files against GitHub asset SHA-256 digests. Inspected account/configuration/log directories for private keys, credentials, shell history and random seeds; checked that home directories are empty, machine IDs are empty and preconfigured system accounts are locked. Live-session credentials are intentionally documented and do not become installed-account passwords.
- The update signing private key is outside the repository and shipped artifacts. Only its public verification key ships. Existing signature, HTTPS credential isolation, package-identity, privilege, password-login and EFI-preservation checks are described in the release verification reports.
- After visibility changed to Public, the installed updater fetched the catalog and complete package anonymously from the configured raw-file URL, verified catalog sequence 2026113008 and matched the published package SHA-256. No token or GitHub API was used.
- Added the exact upstream [corresponding source](CORRESPONDING-SOURCE.md) beside the ISO downloads. Immutable historical package bytes and signed catalogs remain intact.

This is a focused publication review, not a claim that the operating system has no vulnerabilities. Physical Acer compatibility, firmware recovery and arbitrary third-party applications remain outside the VM test coverage. Test limitations and the risk notice remain visible.
