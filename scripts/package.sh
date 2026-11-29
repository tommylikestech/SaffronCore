#!/usr/bin/env bash
set -euo pipefail
SOURCE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
DESTINATION=${1:?Pass the output .deb path}
STAGING=$(mktemp -d)
trap 'rm -rf -- "$STAGING"' EXIT
python3 "$SOURCE/scripts/generate-assets.py"
rsync -a --exclude='__pycache__' "$SOURCE/packages/saffroncore-desktop/root/" "$STAGING/"
mkdir -p "$STAGING/DEBIAN" "$(dirname -- "$DESTINATION")"
cp "$SOURCE/packages/saffroncore-desktop/debian/"* "$STAGING/DEBIAN/"
if [[ -n ${SAFFRONCORE_PACKAGE_VERSION:-} ]]; then
    [[ $SAFFRONCORE_PACKAGE_VERSION =~ ^1\.2\.[0-9]+$ ]] || exit 2
    sed -i "s/^Version: .*/Version: $SAFFRONCORE_PACKAGE_VERSION/" "$STAGING/DEBIAN/control"
    sed -i "s/^SAFFRONCORE_VERSION=.*/SAFFRONCORE_VERSION=$SAFFRONCORE_PACKAGE_VERSION/" "$STAGING/etc/saffroncore-release"
fi
mkdir -p "$STAGING/usr/share/doc/saffroncore-desktop"
cp "$SOURCE/RISK-NOTICE.txt" "$STAGING/usr/share/doc/saffroncore-desktop/"
cp "$SOURCE/docs/SIGNATURE-DESKTOP.md" "$SOURCE/docs/PRODUCTIVITY-BAR.md" "$STAGING/usr/share/doc/saffroncore-desktop/"
mkdir -p "$STAGING/usr/share/doc/saffroncore-desktop/examples"
cp "$SOURCE/examples/productivity-progress.py" "$STAGING/usr/share/doc/saffroncore-desktop/examples/"
(cd "$STAGING" && find etc -type f -printf '/%p\n' | sort > DEBIAN/conffiles)
find "$STAGING" -type f -exec chmod 644 {} +
find "$STAGING" -type d -exec chmod 755 {} +
chmod 755 "$STAGING/DEBIAN/preinst" "$STAGING/DEBIAN/postinst" "$STAGING/DEBIAN/postrm" "$STAGING/usr/bin/"*
dpkg-deb --root-owner-group --build "$STAGING" "$DESTINATION"
