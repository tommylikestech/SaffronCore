# Testing the independent SaffronCore desktop

This guide covers 2.2 Beta 1 on the Testing channel. **The update retires
the GNOME desktop at restart.** See [the beta record](VERIFICATION-2.2.0-beta1.md)
for the supported upgrade path and test limits. Stable remains on 2.1.0.

## Complete package build

Use Debian 13 amd64 with the dependencies documented by the native security,
lock-screen and greeter build recipes. In particular, the compositor development
ABI and SDDM helper are pinned; do not replace them with unchecked versions.
Build all packages into one new directory:

```sh
python3 scripts/sync-version.py --check
version=$(cat VERSION)
output=$(mktemp -d "../build-${version}.XXXXXX")
bash scripts/package.sh "$output/saffroncore-desktop_${version}_all.deb"
for recipe in package-native.py package-greeter.py package-native-security.py \
              package-lockscreen.py package-greeter-recovery.py package-native-desktop.py; do
    python3 "scripts/$recipe" "$output" || exit 1
done
python3 scripts/package-recovery.py \
    "$output/saffroncore-desktop_${version}_all.deb" \
    "$output/saffroncore-recovery-update_${version}_all.deb" --include-native
python3 scripts/package-usb.py \
    "$output/saffroncore-recovery-update_${version}_all.deb" \
    "$output/SaffronCore-${version}-USB.zip" --development
(cd "$output" && sha256sum ./*.deb > SHA256SUMS)
```

There are thirteen packages, including the optional `saffroncore-gnome-session`
adapter. The native image installs the other twelve. The complete updater contains a transitional adapter plus the native
profile and hash-pinned prerequisites in `packages/native-migration-dependencies.json`.
The installed 2.1 client limits the entire recovery package to 32 MiB.
Installing the updater alone leaves the running desktop unchanged. Preparing
and restarting performs the desktop transition.

## Fresh native image

The image build requires a dedicated Linux filesystem directory, live-build,
debootstrap and the package build dependencies. Run as root in the dedicated
build environment, with new build and output directories:

```sh
SAFFRONCORE_EDITION=native \
SAFFRONCORE_BUILD_DIR=/var/tmp/saffroncore-native-build \
SAFFRONCORE_OUTPUT_DIR=/var/tmp/saffroncore-native-output \
    bash scripts/build.sh
```

The recipe copies the configuration before selecting the profile. It refuses
to mix editions in a cached build tree. The SaffronCore theme provides SDDM's
theme dependency, avoiding its recommended Plasma theme and desktop. Image
checks reject an unintended GNOME, Plasma, Xfce or MATE desktop. Useful GTK,
keyring, portal, NetworkManager and user applications remain.

The live session and Calamares explicitly select `saffroncore-native`. Automatic
login is a live-session convenience. Installed automatic login is off by default
and remains an explicit installer choice; ordinary installations require the
password chosen during setup. The ISO uses Debian's signed boot chain and the
existing no-NVRAM/no-firmware-flash boot policy.

## In-place upgrade from 2.1

Start with an installed SaffronCore 2.1.0 x86-64 system and a full restorable
backup. Select Testing in Home and check for updates. Review the GNOME removal
warning in the release notes before preparing 2.2. Use a snapshot for VM tests.
If a third-party application requires the retiring desktop, the update stops.
Check the log before retrying. If the recovery package is already installed,
use Home's local Prepare action or `sudo saffroncore-system-update --prepare`.
Cancel before restart to keep the old desktop. After installation, restore
your full backup to return to the previous desktop.

The tested migration selected SDDM in Debian's display-manager configuration,
set `/etc/X11/default-display-manager` to `/usr/bin/sddm`, and enabled
`sddm.service` as `display-manager.service`. It did not restart a display manager
under an active desktop. APT's removal plan was then checked to preserve all
twelve native/shared packages before removing GNOME Shell, session, Settings,
GDM, Software and their extension tools. Do not remove packages merely because
their names contain `gnome`, and do not run a blanket `autoremove`.

After a normal restart, sign in with the existing account and check files,
preferences, saved networks, password authentication and boot entries. Restoring
the snapshot/full backup is the tested rollback boundary; changing the update
channel does not downgrade the machine.

## Subsequent in-place updates

On an already-native development system, use the matching USB bundle's
`START-HERE.txt`. Install its updater package, then use Home → SaffronCore updates
to check, prepare, optionally cancel, and explicitly restart. The native profile
must remain native after reboot. Stable and Testing have separate signed release selections.
No installation or restart happens merely because someone logs in or checks.
