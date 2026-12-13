# Sources and licensing

The local alpha18 native input module is original GPL-3.0-or-later SaffronCore
code. Its source, metadata and build recipe ship in the native module package.
It uses Debian libinput's public configuration API; libinput's existing notices
remain installed. QA virtual-input tools are not shipped dependencies. Future
public images must include these exact library versions in their source audit.

SaffronCore combines original integration with unmodified packages downloaded from Debian's signed repositories. The package manifest in the release output is the inventory of actual versions. Each package carries its own copyright and license notices in `/usr/share/doc/<package>/copyright`.

- [Debian 13](https://www.debian.org/releases/trixie/) supplies the operating system and security updates.
- [Debian live-build](https://live-team.pages.debian.net/live-manual/html/live-manual/index.en.html) assembles the live image.
- [GNOME](https://www.gnome.org/) supplies the desktop and core apps.
- [Dash to Dock](https://micheleg.github.io/dash-to-dock/) and [Blur my Shell](https://github.com/aunetx/blur-my-shell) are installed from Debian, not fetched from mutable extension download URLs.
- [Calamares](https://calamares.io/) and Debian's calamares-settings-debian provide the installer. The build hook retains the Debian installer sequence and changes branding and offline integration. The package retains its license notices.
- SaffronCore retains its original generated SVG app icons and inherits Papirus, Adwaita and hicolor for missing icons. Papirus and upstream application artwork remain covered by their own Debian-packaged licenses and notices. App names and IDs identify the applications; they do not imply endorsement. Inter supplies desktop typography and retains its upstream font license.
- Redistributable non-free firmware and Intel media packages are included from Debian's non-free and non-free-firmware components; they are not relicensed as SaffronCore code.

Original SaffronCore SVG artwork, GTK app, extension, scripts and integration files are licensed GPL-3.0-or-later. There are no Apple assets, fonts or proprietary macOS components in this project. Debian, GNOME, Intel and AMD names describe compatibility and upstream software, not endorsement.

[Logo provenance](LOGO-PROVENANCE.md) records the current mark's SVG generator and review limits. [Artwork and icon inventory](ARTWORK-AND-ICONS.md) distinguishes project drawings from Debian-provided assets. Package licensing and provenance checks are not a comprehensive copyright or trademark clearance opinion.

Package copyright notices remain in the image. The public binary release includes the exact Debian source archives and SaffronCore integration source described in [CORRESPONDING-SOURCE.md](CORRESPONDING-SOURCE.md). Those archives cover the upstream versions in all three published Version 1 ISOs.

## Native 2.2 development dependencies

The optional prototype uses Debian's Wayfire, wlroots, GTK4 layer-shell, swaylock,
swayidle, mako, mate-polkit and xdg-desktop-portal-wlr packages. Their Debian
copyright files remain installed. No upstream trademarks or artwork are replaced
with claims of SaffronCore ownership.

`vendor/wayfire-session-lock` contains the MIT-licensed upstream session-lock
source at commit `4dc41b8d32236925a85ef6385b7f016114289958`, including the reviewed
failure-protection changes in Wayfire PR #2550. The separate development module
retains its MIT notice and ships its exact source, provenance and source checksum
inside `/usr/share/doc/saffroncore-wayfire-security`. It does not overwrite the
Debian module. This is a development backport, not a published binary release.

The adjacent `software-sync.cpp` and read-only `desktop-bridge.cpp` modules are
original SaffronCore code under GPL-3.0-or-later, with full source, source hashes
and license included in the same package. The upstream lock source remains MIT.
The bridge reports compositor input inhibition; it cannot unlock a session.
The bridge build uses Debian's `nlohmann-json3-dev` headers (MIT); their installed
copyright notice is copied into the module package, and corresponding-source
coverage must include the exact build inputs before publication.

The native session recommends Debian's `mpv-mpris` so the existing mpv player can
use standard media controls. Version `0.7.1-1+b1` was tested, with its Expat/MIT
notice retained at `/usr/share/doc/mpv-mpris/copyright`. This does not require a
new player or storefront. All newly added upstream packages still need inclusion
in the next public release's complete source/notice coverage audit.

The native appearance Settings adapter is original GPL-3.0-or-later code. Its
nine accent RGB constants are public `AdwAccentColor` API values, documented in
[the native architecture record](NATIVE-2.2-AUDIT.md#native-appearance-portal--december-6).
It does not copy libadwaita implementation code, artwork or a separate theme;
Debian's libadwaita package retains its own LGPL notice.

The optional native session includes Flathub's official repository descriptor
and public verification key, not Flathub application binaries or artwork.
[Application infrastructure](NATIVE-APPLICATIONS.md#metadata-provenance) records
the exact source URL, checksum and key fingerprint. Flathub is removable; each
application/runtime has its own license. No storefront is a native dependency.

Native Home reads the installed `xkb-data` keyboard catalog and symbols files.
It adds no copied keyboard database. Debian's package retains its copyright
notice at `/usr/share/doc/xkb-data/copyright`; future image/source inventories
must retain that coverage. SaffronCore's layout-selection adapter is original
GPL-3.0-or-later code.

The native lock-screen package uses pinned Swaylock 1.8.2 under its MIT license.
Its existing password/PAM core is retained, with original GPL-3.0-or-later
SaffronCore presentation and integration. The package ships the full upstream
archive, exact patch, new sources, provenance, build script and both licenses
under `/usr/share/doc/saffroncore-lockscreen`. Existing SaffronCore branding is
reused; no third-party login-screen artwork is copied. See
[authentication boundaries](NATIVE-AUTHENTICATION.md). Debian's PAM configuration
remains owned by the required swaylock package. Cairo, Pango, GdkPixbuf and
systemd remain dynamically linked Debian libraries with their installed notices.

The optional `saffroncore-greeter-theme` is original GPL-3.0-or-later Qt Quick
presentation code. It reuses existing SaffronCore artwork and the licensed Inter
font. SDDM, Weston and Qt remain unmodified Debian packages with their installed
notices; no external theme, icons or authentication frontend were copied. See
[greeter boundaries](NATIVE-GREETER.md). A future public image must include the
exact added packages in its complete notice and corresponding-source inventory.

Alpha16's separate optional `saffroncore-greeter-recovery` modifies only SDDM's
unprivileged Wayland launcher. It ships the full pinned upstream/Debian source
archives, descriptor/checksums, upstream and Debian notices, extracted unchanged
LGPL exit-status enum, exact process-supervision patch and original build recipe.
The helper is GPL-2.0-or-later; SaffronCore integration is GPL-3.0-or-later.
PAM/root daemon sources are not modified. See NATIVE-GREETER-RECOVERY.md for the
development-only compatibility and recovery limits. The earlier alpha15 statement
about an entirely unmodified SDDM applies to that frozen checkpoint, not this
optional helper package. No upstream theme artwork is used by the SaffronCore UI;
the complete source archive retains its own artwork and notices for provenance.

The native Home Bluetooth panel and its on-demand pairing agent are original
GPL-3.0-or-later SaffronCore code using BlueZ's public D-Bus interfaces. BlueZ
keeps its Debian notices and bonding/security implementation. No third-party
Bluetooth frontend, icon collection or copied implementation is included.
The btvirt peer, virtual controllers and bluez-test-tools used in the disposable
VM are QA-only and are absent from package dependencies and delivered payloads.
The next public image audit must still inventory the exact BlueZ version and
corresponding-source coverage. See NATIVE-BLUETOOTH.md.

Home's date/time adapter, calendar validation and Shell time-zone refresh are
original GPL-3.0-or-later SaffronCore code over systemd-timedated, GTK/libadwaita
and Python zoneinfo. Debian systemd and tzdata retain their installed notices.
No time-zone database or third-party settings frontend is copied. The optional
time-sync provider used in QA is absent from the new package's dependencies;
future images must inventory whichever supported provider they include.
See NATIVE-TIME.md for authorization and clock-write boundaries.

Alpha21's lock-screen patch adds original display-length metadata to upstream
input operations, correcting UTF-8 mask-dot counting without changing PAM,
credential bytes or transport. The complete exact patch and regression-test source
are included under the existing MIT/GPL notices. The build-only sanitizer test
executable is absent from installed payloads. See NATIVE-AUTHENTICATION.md.

## 2.2 Beta 1 desktop migration

The recovery package redistributes 64 unmodified Debian binary packages for
the native desktop transition. Their exact names, versions, architectures,
download URLs and SHA-256 hashes are in
[`native-migration-dependencies.json`](../packages/native-migration-dependencies.json).
Read each package's `/usr/share/doc/<package>/copyright` file for individual
license terms. [Corresponding source](CORRESPONDING-SOURCE.md) covers the
recovery archive as well as the image. The modified login helper, lock screen
and Wayfire modules retain the upstream sources and notices described above.
