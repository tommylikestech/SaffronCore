# Wayfire session-lock backport

MIT-licensed upstream source from Wayfire commit
`4dc41b8d32236925a85ef6385b7f016114289958`, the reviewed head of
[upstream PR #2550](https://github.com/WayfireWM/wayfire/pull/2550), merged on
25 March 2025. `LICENSE` retains the upstream notice. `session-lock.cpp` is the
unmodified upstream file at that commit; its difference from v0.9.0 is confined
to covering outputs with no lock surface and handling an early locker crash.

`debian-0.9-compat.patch` is applied during compilation. The first unmodified
backport retest still exposed desktop pixels. Debian 0.9's Cairo helper uses
text cropping and rounded backgrounds, so these were investigated, but changing
them did not resolve the failure. The
development patch replaces that failure-only text texture with a full-output
black fill, declares the covered damage region opaque so desktop rendering
underneath is excluded, and explicitly damages the output when showing it.
Changing Cairo crop settings, drawing a black rectangle without opaque-region
handling, and forcing full repaint each failed the pixel test. The first
opaque-region diagnostic retest covered every desktop pixel (72 cursor pixels
remained), but removing diagnostic pixel readback exposed a rendering completion
problem in later sequences. The candidate explicitly completes the fallback fill
with `glFinish()` before handing off that buffer. This synchronization applies only
to the failure fallback, not ordinary desktop animations or PAM lock surfaces.
Repeated final-package tests are required; the observed VM behavior does not yet
establish a general hardware root cause. No text layout is used for this boundary.
Normal PAM lock surfaces are unchanged. The patch also carries the later
upstream 0.11 lock-surface ownership, destroy-callback and output lifetime guards
(commit `d39902379c5737eebe1dc3a830659fa3f0fa22e0`), plus defensive map
lookups: do not access the lock object after the DESTROYED state frees it or
dereference a removed output. The package includes the exact compiled source
alongside the upstream source and patch. These differences require dedicated
pixel-coverage, early-crash and normal-unlock tests; source review alone is not
acceptance evidence.

The installed Debian 13 Wayfire 0.9.0-5 reproduced the privacy failure: the server
acknowledged LOCKED while the Notes window remained visible when the client had
not submitted any surfaces. The regression client is in `tests/`; it refuses to
run outside QEMU and is never packaged.

This module is built as `saffroncore-session-lock`, a separate plugin name and
file. It does not overwrite Debian's module, alter PAM, collect passwords or
change firmware. The native session loads this module instead of `session-lock`.
GNOME remains unaffected. Building against Debian's headers avoids a compositor
rewrite. The development package deliberately requires the tested Wayfire ABI;
rebuild/retest or retire the backport before allowing a compositor upgrade.
This temporary exact dependency is not a production update policy.
