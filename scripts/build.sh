#!/usr/bin/env bash
set -euo pipefail
SOURCE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
BUILD=${SAFFRONCORE_BUILD_DIR:-/var/tmp/saffroncore-build}
VERSION=$(cat "$SOURCE/VERSION")
OUTPUT=${SAFFRONCORE_OUTPUT_DIR:-$SOURCE/out/$VERSION}
export SAFFRONCORE_BUILD_VERSION=$VERSION
if [[ $EUID -ne 0 ]]; then
    echo 'Run with sudo; live-build needs root for mounts and debootstrap.' >&2
    exit 1
fi
for tool in lb debootstrap dpkg-deb rsvg-convert xcursorgen rsync xorriso; do
    command -v "$tool" >/dev/null || { echo "Missing build tool: $tool" >&2; exit 1; }
done
[[ $BUILD != / && $BUILD != "$SOURCE" && $BUILD != /mnt/* ]] || { echo 'Use a dedicated Linux filesystem build directory.' >&2; exit 1; }
mkdir -p "$BUILD" "$OUTPUT"
rsync -a "$SOURCE/auto/" "$BUILD/auto/"
rsync -a "$SOURCE/config/" "$BUILD/config/"
mkdir -p "$BUILD/config/includes.chroot/usr/lib/saffroncore-build"
cp "$SOURCE/tests/validate-settings.py" "$BUILD/config/includes.chroot/usr/lib/saffroncore-build/validate-settings.py"
find "$BUILD/config/includes.chroot" -type d -exec chmod 755 {} +
find "$BUILD/config/includes.chroot" -type f -exec chmod 644 {} +
chmod +x "$BUILD/auto/config" "$BUILD"/config/hooks/live/*.hook.*
desktop_version=$(sed -n 's/^Version: //p' "$SOURCE/packages/saffroncore-desktop/debian/control")
updater_version=$(sed -n 's/^Version: //p' "$SOURCE/packages/saffroncore-recovery-update/debian/control")
desktop="saffroncore-desktop_${desktop_version}_all.deb"
updater="saffroncore-recovery-update_${updater_version}_all.deb"
mkdir -p "$BUILD/config/packages.chroot"
bash "$SOURCE/scripts/package.sh" "$OUTPUT/$desktop"
python3 "$SOURCE/scripts/package-recovery.py" "$OUTPUT/$desktop" "$OUTPUT/$updater"
python3 "$SOURCE/scripts/package-usb.py" "$OUTPUT/$updater" "$OUTPUT/SaffronCore-${VERSION}-USB.zip"
cp "$OUTPUT/$desktop" "$OUTPUT/$updater" "$BUILD/config/packages.chroot/"
for component in saffroncore-core saffroncore-shell saffroncore-home saffroncore-notes; do
    cp "$OUTPUT/${component}_${VERSION}_all.deb" "$BUILD/config/packages.chroot/"
done
cd "$BUILD"
lb config
lb build 2>&1 | tee "$OUTPUT/build.log"
ISO=$(find "$BUILD" -maxdepth 1 -name '*.hybrid.iso' -print -quit)
[[ -n $ISO ]] || { echo 'Build completed without an ISO.' >&2; exit 1; }
cp "$ISO" "$OUTPUT/saffroncore-${VERSION}-amd64.iso"
cp chroot/usr/share/saffroncore/package-manifest.tsv "$OUTPUT/package-manifest.tsv"
cd "$OUTPUT"
sha256sum saffroncore-${VERSION}-amd64.iso saffroncore-*_${VERSION}_all.deb SaffronCore-${VERSION}-USB.zip > SHA256SUMS
echo "SaffronCore image ready: $OUTPUT/saffroncore-${VERSION}-amd64.iso"
