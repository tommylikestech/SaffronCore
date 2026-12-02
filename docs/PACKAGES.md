# SaffronCore packages

Starting with 2.0.0, the desktop has its own maintained component packages.

| Package | Responsibility |
| --- | --- |
| `saffroncore-core` | Shared original icons, wallpapers, version data and GTK surfaces |
| `saffroncore-shell` | Shelf, app library, Spaces, control center, notifications, branded authentication and Ask |
| `saffroncore-home` | Searchable Settings hub with embedded SaffronCore and package update pages |
| `saffroncore-notes` | Local notes and tasks |
| `saffroncore-desktop` | System integration, security defaults, session setup, installer and exact component dependencies |
| `saffroncore-recovery-update` | Update interface, privileged offline installer and the complete verified desktop/component payload |

For normal upgrades, use **Home → SaffronCore updates** or the complete **USB update bundle**.
Do not install a lone component as a substitute for the full system update.
All component versions are aligned. The updater verifies every bundled package's
identity, version and SHA-256, simulates the dependency plan, and allows only
those SaffronCore packages and two verified Fastfetch dependencies to change
during its offline phase. Starting in 2.0.1, the complete updater embeds
Debian's `fastfetch` and `libyyjson0`, pinned in `packages/release-dependencies.json`.
These retain upstream identity, architecture, version and license notices.
Already-installed equal or newer versions are retained. The offline phase
does not install arbitrary repository dependencies.

Home requires updater interface version 2.0 or later, rather than pinning the
updater package to the current desktop version. OTA installs its newer updater
before preparing the desktop payload; this must not require removing Home or
leave an unsatisfied dependency if the user cancels preparation. Future updater
releases must retain the integrated `UpdatePages` interface until the desktop
upgrade finishes, or negotiate a new capability and use the standalone fallback.

Existing 1.x files move between package ownership during installation. Personal
files, Notes data and dconf settings stay in their existing locations. Components
declare the required Debian `Breaks`/`Replaces` relationship to the old monolithic
desktop package. The main Settings desktop entry is diverted and restored on removal; GNOME’s
advanced device panels remain installed. The former Settings pin is merged
into Home once. No firmware flashing or new bootloader policy is introduced.

The source stays together under `packages/saffroncore-desktop/root`; the explicit
ownership map is `packages/components.json`. `scripts/package.sh` builds all five
desktop packages into the destination directory. `scripts/package-recovery.py`
requires those matching files and embeds them in the complete updater. Both
the full ISO recipe and the trusted-image refresh install the complete set.

Debian packages retain their upstream names, licenses and security updates.
SaffronCore does not claim ownership of GNOME, the kernel or third-party apps.
