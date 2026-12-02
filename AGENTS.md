# Working on SaffronCore

SaffronCore is a Debian 13 / GNOME 48 distribution with its own desktop packages.
Preserve the user's data, existing customization and the documented boot policy.

## Release work

- Follow `docs/PUBLIC-RELEASE.md#release-acceptance` before publishing an ISO or
  update. Read the current version's verification record and distinguish new
  results from historical evidence.
- Test real user paths, not only syntax or mocked calls: essential device
  settings, update check/prepare/cancel/restart, password login, notification
  actions, and the visible desktop. Cover the workflows changed by the release.
- Freeze artifacts, verify their checksums, test an actual in-place upgrade with
  data preservation, boot the ISO and complete a fresh installation. If payload
  bytes change afterward, rerun the affected checks against the new artifacts.
- Keep source/package identity and `VERSION` aligned with `scripts/sync-version.py`.
  Check the instructions inside the delivered USB bundle, not only source docs.
- Compare uploaded files with the signed local manifest and verify the anonymous
  text feed/downloads before reporting publication complete. The updater uses
  signed ordinary HTTPS files, not GitHub's API.
- Record failures and coverage limits honestly. VM results do not certify all
  physical firmware, encrypted installations or dual-boot arrangements. Do not
  describe an untested release as flawless or universally compatible.

## Changes to preserve

- Keep administrator authentication and native hardware/security services.
- Never embed a signing private key, token, real account password or QA-only
  extension in packages or images. QA belongs in disposable virtual machines.
- Follow `docs/BOOT-POLICY.md`; do not flash firmware or rewrite boot priority
  as a side effect of a desktop update.
- Preserve existing artwork unless a specific, documented licensing problem is
  found. Keep third-party notices and corresponding-source coverage current.
- Prefer bounded, event-driven desktop code. Respect reduced motion and the
  user's explicit settings; avoid automatic installation or restart at login.
