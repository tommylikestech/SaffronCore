# Corresponding source for SaffronCore releases

The [Version 1 release](https://github.com/tommylikestech/SaffronCore/releases/tag/v1.0-first-release) includes `SaffronCore-Version-1-Corresponding-Source-01.tar` through `-04.tar`, `binary-sources.json`, `source-files.json` and `SOURCE-SHA256SUMS` beside the binary downloads. Each tar is independently extractable; download all four for the whole ISO. They contain the exact Debian source packages, including original archives, Debian patches and `.dsc` descriptions, for 944 upstream source-package versions. They also cover the upstream package versions in the legacy `v1.0` and `v1.0.1` ISOs.

Verify and extract on Linux:

```sh
sha256sum -c SOURCE-SHA256SUMS
for archive in SaffronCore-Version-1-Corresponding-Source-*.tar; do
    tar -xf "$archive"
done
```

`binary-sources.json` maps installed binary packages to source names and versions. `source-files.json` records the original Debian HTTPS URLs, byte lengths and SHA-256 hashes. Debian source indexes were authenticated with the Debian archive keyring, and every downloaded file was checked against its SHA-256 from those indexes. The source copies remain with the release rather than relying on upstream mirrors to retain older versions.

To unpack a particular Debian source package, use `dpkg-source -x debian-source/NAME_VERSION.dsc`; its `debian/` directory contains Debian's build rules and patches. Build requirements are listed in the `.dsc` and `debian/control`. Binary package licenses and notices remain in the image under `/usr/share/doc/PACKAGE/copyright`, including firmware redistribution notices. Source archives do not relicense their contents.

SaffronCore's own interpreted applications, extension, original artwork, package maintainer scripts and image-building configuration are in this repository. The exact source for the final Version 1 packages is tag [`v1.0-first-release`](https://github.com/tommylikestech/SaffronCore/tree/v1.0-first-release). Earlier packages correspond to their release tags and Git history. GitHub's source ZIP/tar downloads contain that integration source; they do not substitute for the separate Debian source archives.

## 1.3.1 installation image

The 1.3.1 ISO retains all upstream binary package versions from Version 1. Its package manifest was compared against Version 1 and the published source mapping: only `saffroncore-desktop` and `saffroncore-recovery-update` changed, both to 1.3.1. The same four source archives linked above cover every unchanged Debian package. SaffronCore package source is tag [`v1.3.1`](https://github.com/tommylikestech/SaffronCore/tree/v1.3.1). The release also includes `iso-build.json` with the maintenance recipe revision and exact input hashes, `ISO-package-manifest.tsv`, and `ISO-SHA256SUMS`. [Build and verification details](ISO-1.3.1.md).

Earlier installation-image downloads were subsequently withdrawn after a
firmware distribution issue was confirmed. Their corresponding-source
archives remain available. The free source of a firmware extractor is
distinct from the separately downloaded firmware it extracts.
[Affected images and correction](FIRMWARE-DISTRIBUTION.md).

## 1.4.0 Stable

The 1.4.0 image is rebuilt with the explicit firmware package list and
automatic firmware inclusion disabled. Every retained upstream binary
package version is covered by the same four Version 1 source archives.
The release's `source-coverage.json` records the manifest comparison;
`ISO-package-manifest.tsv` records the actual image contents. The archives
are kept available even where a package is no longer included in the ISO.

The two SaffronCore packages are version 1.4.0; their applications, extension,
original artwork, maintainer scripts and full build recipe are at tag
[`v1.4.0`](https://github.com/tommylikestech/SaffronCore/tree/v1.4.0).
Installed notices remain under `/usr/share/doc`. The repository's GPL
license does not replace the licenses of the included Debian packages.

## 1.4.1 Stable maintenance update

The 1.4.1 ISO retains the 1.4.0 Debian package versions and firmware selection.
Only the two SaffronCore packages change. The existing four source archives
cover all 1,628 upstream binary versions in the image; `source-coverage.json`
and `ISO-package-manifest.tsv` accompany the release. SaffronCore integration
source is tag [`v1.4.1`](https://github.com/tommylikestech/SaffronCore/tree/v1.4.1).
The release includes input/output hashes and the recipe revision in `iso-build.json`.

## 2.0.0 desktop release

The 2.0.0 ISO retains the same 1,628 upstream binary versions and firmware
selection. The four corresponding-source archives above still cover them all.
There are now six SaffronCore packages: desktop integration, Core, Shell,
Home, Notes and the complete recovery updater. Their source, ownership map,
maintainer scripts and build recipes are at tag
[`v2.0.0`](https://github.com/tommylikestech/SaffronCore/tree/v2.0.0).
The release includes the 1,634-package manifest, source-coverage audit,
signed artifact checksums and ISO input/output provenance.

## 2.0.1 maintenance release

The existing archives cover the unchanged 1,628 upstream packages. Two added
binaries, `fastfetch` 2.40.4+dfsg-1 and `libyyjson0` 0.10.0+ds-1+b1, are covered
by `saffroncore-2.0.1-additional-sources.tar.xz` in the 2.0.1 release. It contains
the complete Debian source packages for Fastfetch and yyjson, including `.dsc`,
upstream archives and Debian packaging, plus a URL/size/SHA-256 manifest checked
against authenticated Debian source indexes. Their notices remain installed.
SaffronCore source and editable artwork generators are at tag `v2.0.1`.

## 2.1.0 Stable

The original 2.1.0 image was promoted unchanged from Testing to Stable. It keeps the 2.0.1 upstream binary versions. The four
Version 1 source archives and `saffroncore-2.0.1-additional-sources.tar.xz`
cover all 1,630 upstream binaries; the additional archive is also included
unchanged with 2.1.0. The release includes `binary-sources.json`, the exact
package manifest, `source-coverage.json` and signed checksums. The six
SaffronCore packages, editable artwork and build recipe correspond to
[the original build source archive](https://github.com/tommylikestech/SaffronCore/releases/download/v2.1.0/saffroncore-2.1.0-source.tar.gz).

## 2.2 Beta 1

[The beta files](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0-beta.1)
include the complete SaffronCore source snapshot, its build scripts and patches,
the 2.0.1 supplementary archive, and
`SaffronCore-2.2.0-beta1-additional-sources.tar`. The latter contains 224 files
for 38 additional source versions including Linux and GStreamer. Combine these
with all four Debian source archives from [Version 1](https://github.com/tommylikestech/SaffronCore/releases/tag/v1.0-first-release).
Use `binary-sources.json` for the installed binary-to-source versions and
`source-files.json` for individual file checksums in the new archive. The
64 Debian migration packages match versions in the ISO mapping. Their original
Debian copyright notices remain inside the individual packages.

## 2.2 Beta 2

The [Beta 2 release](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0-beta.2)
includes the SaffronCore source snapshot, build scripts, patches, package
manifest, source mappings and third-party notices. The installed upstream
package versions match Beta 1. The two supplementary archives from 2.0.1
and Beta 1 are included byte for byte and retain their original names.
Combine them with the four [Version 1 Debian source archives](https://github.com/tommylikestech/SaffronCore/releases/tag/v1.0-first-release).
The optional Waydroid runtime and Android images are downloaded separately
only after an administrator opts in. They are absent from the ISO and updater.

## 2.2 Beta 3

The [Beta 3 release](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0-beta.3)
includes the SaffronCore source snapshot, build scripts and patches, package
manifest, binary and source mappings, migration list and third-party notices.
Upstream versions match Beta 2. Use both supplementary archives included
under their original 2.0.1 and Beta 1 names along with the four
[Version 1 Debian source archives](https://github.com/tommylikestech/SaffronCore/releases/tag/v1.0-first-release).
ClamAV and its definitions, gocryptfs, Waydroid and the Vanilla Android
images are separate opt-in downloads.

## 2.2 Beta 4

[Beta 4](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0-beta.4)
includes the native source snapshot, build scripts and patches, notices,
binary and source mappings and both supplementary archives named above.
Combine these with the four Version 1 Debian source archives. The upstream
versions match Beta 3. The optional F-Droid client, Android apps and Android
runtime images are downloaded separately. No APK is bundled.

## 2.2.0 Stable

The [desktop source guide](OPEN-SOURCE.md) links to the editable components,
explains their licenses and lists packages outside Debian main.

For [2.2.0 Stable](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0),
start with `SaffronCore-2.2.0-source.tar.gz` for the integration code.
Use `package-manifest.tsv` and `binary-sources.json` for the installed versions.
Combine the four [Version 1 Debian source archives](https://github.com/tommylikestech/SaffronCore/releases/tag/v1.0-first-release)
with these three archives from the 2.2 release.

- `saffroncore-2.0.1-additional-sources.tar.xz`
- `SaffronCore-2.2.0-beta1-additional-sources.tar`
- `SaffronCore-2.2.0-additional-sources.tar`

The last archive adds the sources for the replacement applications and
their dependencies, Syslinux for BIOS media, fwupd-efi and nlohmann-json3.
The 2.2 notices archive includes an inventory of package notices, the
Version 1 checksum list and its source file index. The separate
`source-files.json` describes the Beta 1 archive. Use `source-files.json` and `2.2.0-source-files.json`
to locate the source files and check their hashes. Keep the notices, build
scripts and matching sources available with any redistributed binaries.
