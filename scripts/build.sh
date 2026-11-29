#!/usr/bin/env bash
set -euo pipefail
SOURCE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
BUILD=${SAFFRON_BUILD_DIR:-/var/tmp/saffron-build}
OUTPUT=${SAFFRON_OUTPUT_DIR:-$SOURCE/out/one}
if [[ $EUID -ne 0 ]]; then
    echo 'Run with sudo; live-build needs root for mounts and debootstrap.' >&2
    exit 1
fi
for tool in lb debootstrap dpkg-deb rsvg-convert rsync xorriso; do
    command -v "$tool" >/dev/null || { echo "Missing build tool: $tool" >&2; exit 1; }
done
[[ $BUILD != / && $BUILD != "$SOURCE" && $BUILD != /mnt/* ]] || { echo 'Use a dedicated Linux filesystem build directory.' >&2; exit 1; }
mkdir -p "$BUILD" "$OUTPUT"
rsync -a "$SOURCE/auto/" "$BUILD/auto/"
rsync -a "$SOURCE/config/" "$BUILD/config/"
mkdir -p "$BUILD/config/includes.chroot/usr/lib/saffron-build"
cp "$SOURCE/tests/validate-settings.py" "$BUILD/config/includes.chroot/usr/lib/saffron-build/validate-settings.py"
find "$BUILD/config/includes.chroot" -type d -exec chmod 755 {} +
find "$BUILD/config/includes.chroot" -type f -exec chmod 644 {} +
chmod +x "$BUILD/auto/config" "$BUILD"/config/hooks/live/*.hook.*
desktop_version=$(sed -n 's/^Version: //p' "$SOURCE/packages/saffron-desktop/debian/control")
updater_version=$(sed -n 's/^Version: //p' "$SOURCE/packages/saffron-recovery-update/debian/control")
desktop="saffron-desktop_${desktop_version}_all.deb"
updater="saffron-recovery-update_${updater_version}_all.deb"
mkdir -p "$BUILD/config/packages.chroot"
bash "$SOURCE/scripts/package.sh" "$OUTPUT/$desktop"
python3 "$SOURCE/scripts/package-recovery.py" "$OUTPUT/$desktop" "$OUTPUT/$updater"
python3 "$SOURCE/scripts/package-usb.py" "$OUTPUT/$updater" "$OUTPUT/Saffron-Version-One-USB.zip"
cp "$OUTPUT/$desktop" "$OUTPUT/$updater" "$BUILD/config/packages.chroot/"
cd "$BUILD"
lb config
lb build 2>&1 | tee "$OUTPUT/build.log"
ISO=$(find "$BUILD" -maxdepth 1 -name '*.hybrid.iso' -print -quit)
[[ -n $ISO ]] || { echo 'Build completed without an ISO.' >&2; exit 1; }
cp "$ISO" "$OUTPUT/saffron-one-generic-amd64.iso"
cp chroot/usr/share/saffron/package-manifest.tsv "$OUTPUT/package-manifest.tsv"
cd "$OUTPUT"
sha256sum saffron-one-generic-amd64.iso "$desktop" "$updater" Saffron-Version-One-USB.zip > SHA256SUMS
echo "Saffron image ready: $OUTPUT/saffron-one-generic-amd64.iso"
