# Corresponding source for Version 1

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
