# Public release review

## Current release: 1.4.0 Stable

Stable and Testing offer the same signed 1.4.0 payload to older clients.
Use [the 1.4.0 update guide](VERSION-1.4.0.md) for the separate System and
Package update controls and the USB fallback. No token or GitHub API is
needed for the public text feed. The [1.4.0 verification record](VERIFICATION-1.4.0.md)
covers the final image, package/source checks and installation/update tests.
Earlier ISO downloads were withdrawn following the documented
[firmware distribution issue](FIRMWARE-DISTRIBUTION.md); their source archives
remain available.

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

This is a focused publication review, not a claim that the operating system has no vulnerabilities. Physical Acer compatibility, firmware recovery and arbitrary third-party applications remain outside the VM test coverage. Experimental status and the risk notice remain visible.
