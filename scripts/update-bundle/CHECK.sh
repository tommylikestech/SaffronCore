#!/bin/sh
set -eu
BUNDLE_DIR=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
exec /bin/sh "$BUNDLE_DIR/INSTALL.sh" --check
