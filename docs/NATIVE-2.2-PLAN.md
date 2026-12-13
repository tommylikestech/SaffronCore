# SaffronCore 2.2 gradual migration

2.1 remains unchanged. Native 2.2 starts as an optional development login session.
No default-session switch, GNOME removal, production release or OTA publication
is part of the first prototype. Package removal must restore the prior login
choices without deleting user files or preferences.

On December 8 the user authorized retiring GNOME after the native environment
works and requested measured optimization. This is the destination of the
migration, not an instruction to remove the currently needed fallback early.
After replacement acceptance, remove GNOME Shell/session and redundant settings
and extension components from the native image and its tested upgrade path.
Preserve shared GTK/GSettings libraries, hardware/security services and user
applications that still need them. Inventory dependency/removal plans before
changing package relationships; do not run an indiscriminate autoremove.
Production publication remains a separate authorization and release gate.

## Stages and gates

1. **Audit and baseline.** Record dependencies, reusable features, compositor
   decision and equivalent measurement method. Create an isolated development
   branch and disposable overlay VM.
2. **Minimal working session.** A separate package supplies a Wayland session,
   original wallpaper and Shelf, real application launching, window management,
   workspace switching, PAM locking, a polkit agent and portal routing. Test
   login/logout and return to GNOME, GTK/Qt/XWayland applications, failed and
   successful password unlock, locker failure and permission prompts. Do not
   use fake controls for missing services.
3. **Desktop feature ports.** Port the Productivity API and MPRIS, notification
   actions/history, Shelf window tracking and ordering, App Library, Focus,
   widgets and Spaces. Retain existing preference values. Test each feature
   before retiring its GNOME adapter.
4. **One Home, native backends.** Add NetworkManager, BlueZ, PipeWire, UPower,
   logind and compositor settings adapters within Home. Cover every required
   category, including accessibility, applications, security and updates.
   Keep working GNOME controls available in the fallback during the transition.
5. **Gestures and cohesive design.** Continuous workspace, library and overview
   gestures; matching keyboard/mouse alternatives; reduced motion. Derive tokens
   from existing typography, warm accent, corners and surfaces. Avoid continuous
   redraw, unbounded artwork caches and permanent blur on every surface.
6. **Application infrastructure and lock.** Test removable Flatpak remotes,
   GTK/Qt appearance, file selection, screen sharing and supported permissions.
   APT and .deb remain. No mandated store. A native branded locker must retain
   PAM and compositor-enforced locking. PINs need a separately reviewed verifier
   and durable rate limiting; never simulate PINs by weakening password policy.
   Fingerprint support is out of scope; face unlock is deferred.
7. **Migration acceptance.** Freeze signed payloads, test real in-place upgrade
   with data and settings preserved, recovery/cancel/restart and channel behavior.
   Boot/install the ISO and apply the repository release-acceptance gates. Test
   real Intel/AMD laptops, encrypted and dual-boot setups without firmware writes.
   Replace GNOME only after security, usability and stability gates pass. Its
   eventual removal is authorized; publication still requires authorization.

## Performance comparison

Record idle account PSS, whole-system available memory and CPU under matched
conditions. Measure Home page latency and launch times separately. Frame pacing,
finger tracking, multi-monitor and battery require accelerated physical hardware
as well as synthetic VM tests. Record missing features next to results; do not
market an incomplete shell's lower memory as a fair production comparison.

## Reversibility and safety

The native package owns only its own files and session entry. It has no firmware,
bootloader, password-policy, account or partition changes and no automatic update
installation. Use a separate per-session configuration; do not overwrite the
user's ordinary Wayfire configuration. Keep native errors in the user journal.
The established GNOME login remains a recovery path. Public feeds and release
artifacts are outside this development branch's publication scope.
