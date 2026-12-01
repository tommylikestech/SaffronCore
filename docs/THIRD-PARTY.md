# Sources and licensing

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
