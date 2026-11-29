# Sources and licensing

SaffronCore combines original integration with unmodified packages downloaded from Debian's signed repositories. The package manifest in the release output is the inventory of actual versions. Each package carries its own copyright and license notices in `/usr/share/doc/<package>/copyright`.

- [Debian 13](https://www.debian.org/releases/trixie/) supplies the operating system and security updates.
- [Debian live-build](https://live-team.pages.debian.net/live-manual/html/live-manual/index.en.html) assembles the live image.
- [GNOME](https://www.gnome.org/) supplies the desktop and core apps.
- [Dash to Dock](https://micheleg.github.io/dash-to-dock/) and [Blur my Shell](https://github.com/aunetx/blur-my-shell) are installed from Debian, not fetched from mutable extension download URLs.
- [Calamares](https://calamares.io/) and Debian's calamares-settings-debian provide the installer. The build hook retains the Debian installer sequence and changes branding and offline integration. The package retains its license notices.
- Papirus supplies application icons. Inter supplies desktop typography.
- Redistributable non-free firmware and Intel media packages are included from Debian's non-free and non-free-firmware components; they are not relicensed as SaffronCore code.

Original SaffronCore SVG artwork, GTK app, extension, scripts and integration files are licensed GPL-3.0-or-later. There are no Apple assets, fonts or proprietary macOS components in this project. Debian, GNOME, Intel and AMD names describe compatibility and upstream software, not endorsement.

Before public binary distribution, retain package copyright notices and provide the corresponding source for GPL-covered binaries, including the exact Debian source versions and SaffronCore changes, according to their license requirements. This local build is not a public release or a completed source-mirror service.
