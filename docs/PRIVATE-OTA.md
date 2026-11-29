# Private OTA testing

The repository and releases are private. **USB updates are recommended. OTA is experimental and may not work.** Install the base Version One recovery package using the USB instructions before testing OTA on an existing preview installation.

Open **Saffron System Update → Online updates · experimental**. Select **Testing**. Use a fine-grained GitHub token restricted to this repository with **Contents: read**. The token stays in the application's memory, is sent only to `api.github.com`, and is stripped from cross-host asset redirects. Closing the app discards it. Do not post tokens in issues or screenshots.

Choose **Check**, then **Download verified update**, then **Install & prepare restart**. Administrator authentication is required only for installation. Save work and restart normally. Installation runs from the internal drive before the desktop loads, then restarts again. The result is shown after login. Downloading does not reboot or install anything.

Testing and Stable read different fixed JSON files under `updates/`. The client does not poll GitHub's release list. Private GitHub files require an authenticated Contents API request; this is still a fixed-file feed. Each envelope has an Ed25519 signature, channel, expiry, increasing sequence, package version, exact length and SHA-256. The administrator helper verifies the downloaded copy again before executing the Debian package. Older package versions and previously accepted sequences are rejected.

Publishing a Testing build does not change Stable. Promotion requires a deliberate maintainer commit to `updates/stable.json`, signed for the stable channel with a new increasing sequence. The private repository remains private unless its owner changes visibility. Making it public later is a separate decision.

The base release uses desktop package **1.2.0** and updater **1.2.0-1**. These internal versions increase past preview 1.0/1.1; the product name is **Version One**. The current private OTA exercise uses **1.2.4 / 1.2.4-1**. It is a maintenance test of the same desktop, allowing a real version upgrade to be tested. Earlier tests are superseded private prereleases; do not install them.

Saffron schedules its restart through `/etc/system-update`, a path [supported by systemd](https://www.freedesktop.org/software/systemd/man/262/systemd.offline-updates.html). This avoids PackageKit clearing the older `/system-update` marker during desktop update activity. If another updater schedules its own work afterward, Saffron preserves that marker and yields without installing concurrently. Finish that update, then prepare Saffron again. If a restart marker disappears, the app reports that it must be prepared again instead of claiming it is still scheduled.

## Maintainer release procedure

1. Build both packages with the next increasing Debian versions. `SAFFRON_PACKAGE_VERSION=1.2.1 bash scripts/package.sh OUTPUT.deb` overrides the desktop package; `scripts/package-recovery.py DESKTOP OUTPUT --version 1.2.1-1` builds its complete updater.
2. Upload the recovery package to a private prerelease. Obtain its fixed asset API URL.
3. Run `scripts/sign-update.py PACKAGE updates/testing.json --key EXTERNAL_PRIVATE_KEY --url ASSET_URL --channel testing --sequence INCREASING_NUMBER`.
4. Commit the signed feed to `main`. Test download, upgrade, restart, login, settings preservation, and failure recovery on a disposable VM and then a spare physical installation.
5. Only after acceptance, sign a stable envelope pointing to the approved asset with a sequence higher than all earlier accepted sequences. Commit that feed separately.

The private signing key is outside this repository and outside the ISO. Back it up securely; the public verification key is shipped in the updater. Feeds expire after 90 days and need renewal even if the package is unchanged. No automatic signing-key rotation or full-filesystem rollback is implemented.

GitHub documents [fine-grained tokens](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens), [raw repository content](https://docs.github.com/en/rest/repos/contents#get-repository-content), and [release-asset downloads](https://docs.github.com/en/rest/releases/assets#get-a-release-asset).
