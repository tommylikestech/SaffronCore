#!/usr/bin/env bash
set -euo pipefail
SOURCE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
DESTINATION=${1:?Pass the output .deb path}
STAGING=$(mktemp -d)
trap 'rm -rf -- "$STAGING"' EXIT
python3 "$SOURCE/scripts/generate-assets.py"
rsync -a --exclude='__pycache__' "$SOURCE/packages/saffron-desktop/root/" "$STAGING/"
mkdir -p "$STAGING/DEBIAN" "$(dirname -- "$DESTINATION")"
cp "$SOURCE/packages/saffron-desktop/debian/"* "$STAGING/DEBIAN/"
if [[ -n ${SAFFRON_PACKAGE_VERSION:-} ]]; then
    [[ $SAFFRON_PACKAGE_VERSION =~ ^1\.2\.[0-9]+$ ]] || exit 2
    sed -i "s/^Version: .*/Version: $SAFFRON_PACKAGE_VERSION/" "$STAGING/DEBIAN/control"
    sed -i "s/^SAFFRON_VERSION=.*/SAFFRON_VERSION=$SAFFRON_PACKAGE_VERSION/" "$STAGING/etc/saffron-release"
fi
mkdir -p "$STAGING/usr/share/doc/saffron-desktop"
cp "$SOURCE/RISK-NOTICE.txt" "$STAGING/usr/share/doc/saffron-desktop/"
(cd "$STAGING" && find etc -type f -printf '/%p\n' | sort > DEBIAN/conffiles)
find "$STAGING" -type f -exec chmod 644 {} +
find "$STAGING" -type d -exec chmod 755 {} +
chmod 755 "$STAGING/DEBIAN/postinst" "$STAGING/DEBIAN/postrm" "$STAGING/usr/bin/"*
dpkg-deb --root-owner-group --build "$STAGING" "$DESTINATION"
