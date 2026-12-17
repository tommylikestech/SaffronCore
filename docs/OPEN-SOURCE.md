# SaffronCore desktop source and licenses

The SaffronCore desktop is open source. The official 2.2.0 installation
image also includes hardware support that carries separate restrictions.

## License for the original work

Copyright © 2026 SaffronCore contributors.

You may use, study, copy, modify and redistribute the original SaffronCore
desktop, applications, artwork, packaging, build scripts and update tools
under the [GNU General Public License](../LICENSE), version 3 or, at your
option, any later version (`GPL-3.0-or-later`). The software is provided
without warranty as described in that license.

This grant covers the contributors’ original work. Upstream software,
bundled dependencies, vendor archives, public repository metadata and
third-party artwork retain their respective terms. A software license
does not grant endorsement by the project or its upstream suppliers.

## Where to find the code

| Component | Editable sources |
| --- | --- |
| Desktop, Shelf, App Library and Spaces | [Shell](../packages/saffroncore-native-session/root/usr/share/saffroncore/native/shell.py), [Spaces](../packages/saffroncore-native-session/root/usr/share/saffroncore/native/spaces.py) and [session modules](../packages/saffroncore-native-session/root/usr/share/saffroncore/native/) |
| Productivity Bar and Control Center | [Bar](../packages/saffroncore-native-session/root/usr/share/saffroncore/native/productivity_view.py) and [controls](../packages/saffroncore-native-session/root/usr/share/saffroncore/native/control_center.py) |
| Home, Ask, Notes, File Check and Vault | [Applications](../packages/saffroncore-desktop/root/usr/share/saffroncore/), [package split](../packages/components.json) |
| Sign-in, lock screen and compositor integration | [Theme](../packages/saffroncore-greeter-theme/), [greeter helper](../packages/saffroncore-greeter-recovery/), [lock screen](../packages/saffroncore-lockscreen/), [Wayfire modules](../packages/saffroncore-wayfire-security/) |
| Updates and installation | [Updater](../packages/saffroncore-recovery-update/), [installer configuration](../packages/saffroncore-desktop/root/etc/calamares/), [image and package recipes](../scripts/) |
| Artwork | [Original icon generator](../scripts/signature-assets.py), [cursors](../scripts/cursor-assets.py) and [artwork record](ARTWORK-AND-ICONS.md) |

The [Wayfire lock integration](../vendor/wayfire-session-lock/) and
[Swaylock source](../vendor/swaylock/) retain MIT notices. The
[SDDM helper](../vendor/sddm/) includes GPL-2.0-or-later code and
LGPL-2.1-or-later headers. The [third-party record](THIRD-PARTY.md)
describes patches, retained notices and source locations. The independent
session continues to use GTK and GNOME® Keyring.

For the exact published build, use [tag v2.2.0](https://github.com/tommylikestech/SaffronCore/tree/v2.2.0)
and the [complete source instructions](CORRESPONDING-SOURCE.md). For the
latest desktop source without the historical update binaries, run this
from a local checkout of the main branch.

```sh
git archive --format=tar.gz --prefix=SaffronCore/ -o ../SaffronCore-desktop-source.tar.gz HEAD -- . ':(exclude)updates'
```

This exports the desktop, apps, updater code, build recipes, vendored sources
and tests. The [native build guide](NATIVE-TESTING.md) explains how to build
from source. Redistributing a whole installation image also requires the
corresponding upstream sources and notices.

## What ships on the 2.2.0 ISO

| Package origin | Count | What it means |
| --- | ---: | --- |
| SaffronCore | 12 | Original integration packages, including the desktop and upstream components described above |
| Debian main | 1,376 | Packages from Debian’s free software archive |
| Debian contrib | 1 | The freely licensed `b43-fwcutter` tool. The [restricted firmware it can extract](FIRMWARE-DISTRIBUTION.md) is excluded. |
| Debian non-free-firmware | 32 | Firmware, CPU microcode and metapackages for hardware support |
| Debian non-free | 1 | `intel-media-va-driver-non-free` contains GPU kernels for which the package lacks editable source |

These are package counts from the signed image inventory. A package can
contain several components. The [34 packages outside Debian main](2.2.0-non-main.tsv)
are listed with exact versions and source descriptors. A Debian source
descriptor can point to an archive containing prebuilt firmware. It does
not establish that the firmware itself is open source. See [Debian’s archive
policy](https://www.debian.org/doc/debian-policy/ch-archive.html#archive-areas).

SaffronCore retains these hardware packages for compatibility with graphics,
wireless adapters and other devices. The 2.2.0 ISO has no fully free hardware
profile. Optional Android images, APKs and applications obtained through
Flatpak or other repositories have their own terms.

## Verify the published record

Download [the 2.2.0 release assets](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0)
into one directory. From a trusted current source checkout with Python 3.11+
and with OpenSSL 3 and dpkg-deb installed, run the following.

```sh
python3 scripts/audit-source-notices.py /path/to/release-files
```

The check uses the checkout’s public key, verifies the signed manifest
and checksums of the records it reads, compares all 1,422 installed
copyright files in the notices archive to their inventory, and checks
the source indices, 64 migration pins and two other updater dependencies.
For 2.2.0, it also compares 104 Python, JavaScript, shell, CSS and QML
files from the source tree’s package roots against the signed updater and
its embedded packages. The comparison excludes generated files, compiled
binaries and scripts without these file extensions. It does not evaluate
every license clause.

The signed `SaffronCore-2.2.0-notices.tar.gz` contains the notices and their
inventory. Installed copies are in `/usr/share/doc/<package>/copyright`.
Some original 2.2.0 packages carry the full GPL text alone in that file.
The original-work grant above applies to those packages too. Subsequent
builds add the attribution, source location and license version alongside
the license text. Published 2.2.0 files and signatures remain unchanged.

If you distribute copies, preserve the applicable notices and licenses,
identify your changes, and provide corresponding source and build materials
as the licenses require. See [Debian’s distribution guidance](https://www.debian.org/CD/vendors/legal)
and [GPLv3](https://opensource.org/license/gpl-3.0). This inventory is a
technical check of the published release. It cannot certify every use or
redistribution in every jurisdiction.
