# How SaffronCore 2.2 is built

SaffronCore is a Linux® distribution for 64-bit Intel and AMD computers.
It brings together Debian 13, an independent Wayland desktop and a signed
system updater. SaffronCore maintains the desktop, device settings, installer
integration and release packages. Debian maintains the base system and most
of the applications and services.

## What runs on the machine

| Layer | Where it comes from |
| --- | --- |
| Startup and hardware | Debian’s Linux kernel, shim, GRUB, firmware, microcode and systemd. The live image also uses Syslinux for legacy BIOS. |
| Sign-in and lock | SDDM, a SaffronCore sign-in theme, a patched launcher and a lock screen based on Swaylock. PAM handles passwords. GNOME® Keyring stores application secrets. |
| Desktop | Wayfire handles Wayland windows and input. SaffronCore supplies the Shell, Shelf, Spaces, App Library, Productivity Bar, Control Center and compositor integration. XWayland supports older applications. |
| Everyday tools | SaffronCore Home, Notes, Tasks, Ask, Clock and Monitor work alongside Debian applications including Thunar, Mousepad, Firefox ESR and mpv. |
| Device settings | Home uses NetworkManager, BlueZ, PipeWire, UPower, logind and polkit. GTK, Qt, desktop portals and shared settings libraries remain available to applications. |
| Software | APT and native Debian packages remain available. Flatpak is installed. The Flathub repository can be removed. No graphical storefront is required. |

The 2.2 desktop runs without GNOME Shell. Some shared libraries and security
services come from GNOME projects. Users migrating from 2.1 can keep their
existing standalone applications or [review the optional replacement list](VERSION-2.2.0.md#switch-desktop-apps).

## From source to installation

1. The [native profile](NATIVE-TESTING.md) selects Debian packages and SaffronCore’s
   [component packages](../packages/components.json). Build scripts under
   [scripts](../scripts) generate the original assets, package the desktop and
   build the login, lock and compositor integrations. The native image installs
   twelve SaffronCore packages. The separately built GNOME adapter is excluded.
2. The 2.2.0 maintenance build reused the verified Beta 4 live image as its base.
   It updated the root filesystem with Debian packages, replaced the old desktop
   apps and installed the new SaffronCore packages. Three unchanged native
   components reused previously built binaries with current package metadata.
   The build regenerated the compressed filesystem, manifest, media labels,
   splash images and checksums and replayed the existing boot layout.
3. Calamares installs the live system. For an existing installation, Home
   verifies a signed HTTPS [release catalog](../updates/releases.txt) and the
   package checksum. After administrator approval the updater stages a local
   copy and applies it at restart. The USB kit carries the same package.
   Debian package updates use APT separately.
4. Optional features download additional software when the user enables
   them. File Check uses ClamAV locally. Vault uses gocryptfs. Android Apps
   uses Waydroid with Vanilla images. Android images, APKs, Google Play
   services and ClamAV definitions are absent from the installation image.
   Separately downloaded software has its own terms.

## What comes with the release

The [release files](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0) include the source snapshot,
[corresponding-source guide](CORRESPONDING-SOURCE.md), package manifest,
binary-to-source mapping, source file hashes and a signed SHA-256 manifest.
The four [original Debian source archives](https://github.com/tommylikestech/SaffronCore/releases/tag/v1.0-first-release)
are part of the source set. Download them as well as the three supplementary
archives. The 2.2 supplement includes Syslinux, fwupd-efi and nlohmann-json3.

`SaffronCore-2.2.0-notices.tar.gz` contains a searchable `inventory.tsv`,
the installed copyright files, common license texts and separate notices for
the BIOS media tools. On a running system, see
`/usr/share/doc/<package>/copyright` and `/usr/share/common-licenses/`.
The integration code uses the [project license](../LICENSE). Each upstream
component retains its own terms, including firmware under separate
redistribution conditions. The [third-party record](THIRD-PARTY.md) identifies
the Wayfire, Swaylock and SDDM modifications, original sources and patches.
See also [artwork sources](ARTWORK-AND-ICONS.md) and the [logo record](LOGO-PROVENANCE.md).

The [verification record](VERIFICATION-2.2.0.md) describes what was checked.
The inventory checks filenames, versions, presence and hashes. It cannot
establish rights to every mark or settle every jurisdiction’s licensing,
patent, export or regulatory requirements. A redistributor should review
the terms for the components and territories involved and keep matching
sources and notices available.

## Project names and policies

SaffronCore is independent of the Debian Project and the GNOME Foundation.
Neither project sponsors or endorses this distribution. Debian is a registered
trademark of Software in the Public Interest, Inc. GNOME® is a registered
trademark of the GNOME Foundation. Linux® is the registered trademark of
Linus Torvalds in the U.S. and other countries.

GTK, Flatpak and Flathub are marks of the GNOME Foundation. Android is a
trademark of Google LLC. Firefox is a Mozilla trademark. Project names
identify components or compatibility. SaffronCore makes no claim of
sponsorship, certification or ownership of upstream brands.

See [Debian’s distribution guidance](https://www.debian.org/CD/vendors/legal),
[Debian trademarks](https://www.debian.org/trademark),
[GNOME Foundation marks](https://foundation.gnome.org/trademark-and-logo/),
[Linux Foundation guidance](https://www.linuxfoundation.org/legal/the-linux-mark)
and [Mozilla’s distribution policy](https://www.mozilla.org/en-US/foundation/trademarks/distribution-policy/).
