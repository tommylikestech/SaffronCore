# SaffronCore 2.1.0 — Testing

An opt-in development release of SaffronCore, based on Debian 13 and GNOME 48.
**Stable remains 2.0.1.** Testing is public, but is not a Stable recommendation.
Back up before updating.

The Productivity Bar rests as a small orb, expands on hover or Super+B,
offers adjustable surface opacity, and displays player-supplied media artwork.
Home adds personal lock-screen clock style, size, tint, date and greeting controls.
Passwords are required for new accounts, with a minimum of four characters.
Longer unique passphrases offer better protection. Native administrator approval,
yescrypt password hashing, hardware services and boot policy are retained.
Updates preserve existing accounts, credentials, personal data and preferences.

## Update or try the ISO

Read the [2.1 guide](docs/VERSION-2.1.0.md) and
[verification record](docs/VERIFICATION-2.1.0.md). In Home → SaffronCore updates,
select **Testing**, then **Check for updates**. Download and prepare the offered
update, save your work, then explicitly choose **Restart & install**.
Checking alone never installs or restarts.

The updater reads signed ordinary HTTPS text files; it does not call GitHub's
API. The [USB/local update](docs/recovery/START-HERE.txt) is the recommended
fallback and does not require booting another ISO. Returning the channel to
Stable does not downgrade an installed 2.1; restore your backup to roll back.

Downloads: [2.1.0 Testing release](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.1.0-testing).
See [boot policy](docs/BOOT-POLICY.md) and
[corresponding source](docs/CORRESPONDING-SOURCE.md). Third-party notices remain
in the docs directory. Physical firmware and dual-boot limits are recorded in
the verification record; no universal hardware guarantee is made.

## Minimum specs

| Component | Requirement |
| --- | --- |
| Processor | 64-bit Intel or AMD (x86-64) |
| RAM | 3 GiB available to the installer |
| Storage | 25 GiB available for installation |
| Installation USB | 8 GB or larger |

These are installer thresholds, not measured smooth-performance minimums.
Reference VM testing uses four virtual cores and 6 GiB RAM. In-place updates
do not require a bootable USB.

## Build locally

On the existing Debian/Ubuntu Linux build environment:

```sh
python3 scripts/sync-version.py --check
bash scripts/package.sh ../artifacts/saffroncore-desktop_2.1.0_all.deb
python3 scripts/package-recovery.py ../artifacts/saffroncore-desktop_2.1.0_all.deb ../artifacts/saffroncore-recovery-update_2.1.0_all.deb
```

All six SaffronCore packages use version `2.1.0`. This source branch is separate
from Stable. Building locally does not publish artifacts or modify the feed.
