# SaffronCore 2.1 — Internal Alpha 1 verification

Local development build, 2 December 2026. Nothing was published to GitHub or
added to a public update feed. The stable checkout remains at 2.0.1, commit
`c96e7a63c5edb3ef3831a2ae465967f25ec5183d`. This separate source repository has
no remotes. Its package version is `2.1.0~alpha1`, below a future `2.1.0`.

## Artifact tested

`saffroncore-recovery-update_2.1.0~alpha1_all.deb` — 1,302,676 bytes.

SHA-256: `b52547114fd4b7a01d3c482b4c81fa3cedce6cf13c4b85663e8882080ccfc835`.

The same package was installed in the VM and is in the final local test kit.
It includes all six SaffronCore components and the two pinned offline Debian
dependencies. 592 packaged files were scanned for private
keys, tokens and QA-only content; 480 package/source
comparisons passed. No such content was found. Component ownership and rejection
of damaged or unsafe payloads also passed. Bundle instructions are compared
with the actual guide inside the updater before ZIP creation.

## Real user paths checked

Tests use a disposable copy-on-write clone of the installed 2.0.1 reference VM,
QEMU/KVM with four virtual cores, 6 GiB RAM and OVMF Secure Boot. The original
reference disk was a read-only backing file. No test account or probe ships.

- Installed the complete local updater, prepared, cancelled, prepared again
  and performed the actual offline restart. Logged in with the original password.
- Compared five personal files, Notes/tasks, file ownership/modes, wallpaper,
  pinned apps, widget and font preferences, account/password state and a locally
  modified configuration. They were preserved. Package dependencies were clean.
- Compared the GRUB menu, every EFI file hash and persistent Boot-variable
  hashes before/after. They were unchanged; Secure Boot remained enabled.
- Hovered the resting orb at left/center/right; expanded and collapsed it with
  the pointer, Super+B and Escape. Tested opacity, reduced motion, auto-hide
  over a real app, always-on mode, fullscreen, overview and the off switch.
- Used a real MPRIS fixture on the session bus. The actual Shell loaded local
  and HTTPS PNG artwork; track changes replaced the cover. Play/pause, next and
  previous reached the player. Artwork opt-out cleared it. Invalid schemes,
  credential URLs, SVG, oversized files/responses, unsafe redirects and FIFOs
  were rejected. Work is bounded and decoding occurs outside Shell.
- Sent an actual native notification, observed the bar animation, withdrew it
  through the native notification service and opened notification history.
  GNOME intentionally retains notices while idle; its timeout policy is kept.
- Locked the real session in Glass and Minimal modes, with different clock
  sizes, date and greeting visibility. Tested 12-hour time, rejection of an
  incorrect password and successful unlock. The bar stayed hidden while locked.
- Used the shipped password dialog, rejected a three-character entry, approved
  the native authentication prompt and changed to four characters. Both GDM
  sign-in and lock-screen unlock accepted it. Yescrypt and native AccountsService
  authentication are retained. Existing login keyrings are not deleted/reset.
- Cancelled account-creation authentication without creating an account. Then
  authenticated and created a passwordless standard account, selected it at
  GDM and reached the desktop without a password. It belonged only to its own
  group and `users`; `sudo -n` failed. The separate administrator kept a password
  and root remained locked.
- Ran real GTK tests for new settings bindings, the local-only update page,
  all Home pages, navigation at 700 × 500, and all 23 native device panels with
  27 direct entries. Advanced native panels continue to open separately.
- Checked all 256 bar-policy combinations and JavaScript/Python/schema syntax.
- Disabled and re-enabled the extension successfully. The current Shell session
  has no JavaScript errors. A native Xwayland-exited diagnostic was recorded
  during the earlier standard-account sign-out; subsequent Wayland sign-in and
  desktop checks passed. The diagnostic is retained in the evidence directory.

## Scope and limits

This is an internal alpha, not release acceptance or a security certification.
No new ISO was produced: the host had roughly 2.5 GiB free and no accessible
external drive. The complete local kit is the test artifact. The alpha installer
configuration now has a four-character minimum with optional automatic sign-in,
but a fresh alpha ISO installation has not been exercised. Its transformation
was checked against the real base configuration; an unavailable PyYAML dependency
was caught and removed from the build hook. A separate administrator is created
first; Home provides the optional passwordless standard account afterward.

Spotify itself, physical Acer hardware, multiple physical monitors, encrypted
installs and new dual-boot installations were not tested. Media testing used an
MPRIS provider and a disposable HTTPS server. Missing or unsupported artwork
falls back to the music icon. No new performance or OLED burn-in guarantee is
made. Existing 2.0.1 ISO/fresh-install results are historical, not alpha results.

Restore a VM snapshot or full backup to return to 2.0.1. The local updater is
not an atomic rollback system. Do not downgrade individual desktop components.
Public-release acceptance in `docs/PUBLIC-RELEASE.md` is still required before
any future public Testing or Stable release.
