#!/usr/bin/env bash
set -euo pipefail
SOURCE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
DESTINATION=${1:?Pass the output .deb path}
STAGING=$(mktemp -d)
trap 'rm -rf -- "$STAGING"' EXIT
python3 "$SOURCE/scripts/generate-assets.py"
python3 "$SOURCE/scripts/sync-version.py" --check
rsync -a --exclude='__pycache__' "$SOURCE/packages/saffroncore-desktop/root/" "$STAGING/"
mkdir -p "$STAGING/DEBIAN" "$(dirname -- "$DESTINATION")"
cp "$SOURCE/packages/saffroncore-desktop/debian/"* "$STAGING/DEBIAN/"
if [[ -n ${SAFFRONCORE_PACKAGE_VERSION:-} ]]; then
    [[ $SAFFRONCORE_PACKAGE_VERSION =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || exit 2
    sed -i "s/^Version: .*/Version: $SAFFRONCORE_PACKAGE_VERSION/" "$STAGING/DEBIAN/control"
    sed -i "s/^SAFFRONCORE_VERSION=.*/SAFFRONCORE_VERSION=$SAFFRONCORE_PACKAGE_VERSION/" "$STAGING/etc/saffroncore-release"
    product_version=$(cat "$STAGING/usr/share/saffroncore/version")
    sed -i "s/$product_version/$SAFFRONCORE_PACKAGE_VERSION/g" "$STAGING/usr/share/saffroncore/os-release" "$STAGING/etc/calamares/branding/saffroncore/branding.desc"
    printf '%s\n' "$SAFFRONCORE_PACKAGE_VERSION" > "$STAGING/usr/share/saffroncore/version"
fi
# A Windows checkout or editor must never put CRLF into Linux scripts/identity.
python3 - "$STAGING" <<'PY'
from pathlib import Path
import sys
for path in Path(sys.argv[1]).rglob('*'):
    if path.is_file() and not path.is_symlink():
        data=path.read_bytes()
        if b'\0' not in data and b'\r\n' in data:
            raise SystemExit('CRLF in Linux package input: '+str(path))
PY
mkdir -p "$STAGING/usr/share/doc/saffroncore-desktop"
cp "$SOURCE/RISK-NOTICE.txt" "$STAGING/usr/share/doc/saffroncore-desktop/"
cp "$SOURCE/docs/SIGNATURE-DESKTOP.md" "$SOURCE/docs/PRODUCTIVITY-BAR.md" "$STAGING/usr/share/doc/saffroncore-desktop/"
cp "$SOURCE/docs/SECURITY.md" "$SOURCE/docs/BOOT-POLICY.md" "$STAGING/usr/share/doc/saffroncore-desktop/"
mkdir -p "$STAGING/usr/share/doc/saffroncore-desktop/examples"
cp "$SOURCE/examples/productivity-progress.py" "$STAGING/usr/share/doc/saffroncore-desktop/examples/"
(cd "$STAGING" && find etc -type f -printf '/%p\n' | sort > DEBIAN/conffiles)
find "$STAGING" -type f -exec chmod 644 {} +
find "$STAGING" -type d -exec chmod 755 {} +
chmod 755 "$STAGING/DEBIAN/preinst" "$STAGING/DEBIAN/postinst" "$STAGING/DEBIAN/postrm" "$STAGING/usr/bin/"*
chmod 755 "$STAGING/usr/libexec/"*
python3 "$SOURCE/scripts/package-components.py" "$STAGING" "$(dirname -- "$DESTINATION")"
dpkg-deb --root-owner-group --build "$STAGING" "$DESTINATION"
