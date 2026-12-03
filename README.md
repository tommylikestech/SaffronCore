# SaffronCore 2.1 — Internal Alpha 1

This is an isolated development snapshot of 2.0.1 with a private 2.1 alpha.
It has no Git remote and is not offered through any public update channel.
Public stable remains 2.0.1. Do not publish this tree or its artifacts.

The Productivity Bar rests as a small orb, expands on hover or Super+B,
offers adjustable surface opacity, and displays player-supplied media artwork.
Home adds personal lock-screen clock style, size, tint, date and greeting controls.
Password authentication, hardware services and boot policy are retained.

Read [the local test guide](docs/recovery/START-HERE.txt) before trying the
complete local update bundle. Test a disposable clone, not your only working OS.
The verification record beside the artifacts distinguishes actual alpha tests
from historical 2.0.1 release evidence.

## Build locally

On the existing Debian/Ubuntu Linux build environment:

```sh
python3 scripts/sync-version.py --check
bash scripts/package.sh ../artifacts/saffroncore-desktop_2.1.0~alpha1_all.deb
python3 scripts/package-recovery.py ../artifacts/saffroncore-desktop_2.1.0~alpha1_all.deb ../artifacts/saffroncore-recovery-update_2.1.0~alpha1_all.deb
```

The product and package identity is `2.1.0~alpha1`, which sorts before the
eventual `2.1.0` release. Internal alpha feed signing is deliberately disabled.
The build does not invoke GitHub, upload files or modify the stable checkout.
Third-party artwork notices and source coverage remain in the docs directory.
