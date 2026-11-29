#!/bin/sh
# Works with sh or bash, from any directory, without executable permissions.
set -eu
BUNDLE_DIR=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
cd -- "$BUNDLE_DIR"
printf '\nChecking that every update file arrived intact...\n'
if ! sha256sum --check SHA256SUMS; then
    printf '\nThe folder is incomplete or damaged. Extract the entire ZIP again.\n' >&2
    exit 1
fi
if [ "$#" -eq 0 ]; then set -- --repair; fi
exec /bin/bash "$BUNDLE_DIR/install-saffroncore.sh" "$@"
