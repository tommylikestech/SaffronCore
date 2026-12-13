# SaffronCore 2.2 architecture audit

The current native startup uses GDM's `RegisterSession(a{sv})` API after the
compositor takes over and before required desktop services start, paired with
`X-GDM-SessionRegisters=true`. This acknowledges compositor takeover, not complete
desktop readiness. It does not start GNOME Session or GNOME Shell. The earlier
late-registration design was corrected after real early-failure/relogin testing
left GDM unable to accept a replacement login. Protocol
reference: [GDM 48 manager interface](https://github.com/GNOME/gdm/blob/48.0/daemon/gdm-manager.xml).

Development snapshot: 4 December 2026. Branch `codex/native-desktop-2.2`,
based on the unchanged 2.1.0 Testing source, commit `2a69e8a`.
This is a local prototype, not an ISO or OTA release. Stable and Testing feeds
continue to point at their existing releases. Published 2.1 remains untouched.

## Scope and reading record

### December 9: native Bluetooth and client-lifetime recovery

Alpha19 moves Bluetooth into Home through the existing BlueZ system service.
Its bounded event-driven model and on-demand agent support explicit pairing,
connection and saved-device permissions without another daemon or root helper.
Actual kernel/BlueZ virtual-adapter tests exposed a discovery-start/close race;
ordered bounded cleanup fixed it, including closing the complete Home app while
bluetoothd was paused. Installed UI, service-loss, hotplug and caller-boundary
tests are recorded in the alpha19 verification section. Physical device/profile
coverage remains open. See NATIVE-BLUETOOTH.md; GNOME is not removed by this stage.

### December 9: native mouse and touchpad controls

Alpha18 moves the Mouse & touchpad panel into Home. Shared peripheral preferences
are translated by the session into private Wayfire configuration. An original
event-driven libinput module fills independent touchpad policy gaps and exposes
bounded read-only hardware state. Native Linux input services remain in use.
The session now retains its startup template across upgrades; typed metadata
checks prevent the new module from aborting an older running compositor.
See NATIVE-INPUT.md and the alpha18 verification record for actual UI, input,
hotplug, upgrade failure/regression and lock tests. No GNOME removal or universal
hardware/performance claim is made.

### December 9: native screen-sharing consent

Alpha17 adds an original short-lived GTK permission window over the existing
xdg-desktop-portal-wlr chooser contract. The backend and PipeWire still own capture;
no extra desktop daemon or permissions database is added. Input, concurrency,
display lifetime and the read-only unlocked-session precondition are bounded.
Explicit grouped choices avoid GTK replacing a removed monitor's selection.
Real portal rejection/capture and visible light/dark, keyboard and hotplug checks
are recorded separately. The basic chooser contract has no verified application
identity or request-lifetime signal; persistent sharing controls and the observed
intermittent first-frame timeout remain work. See NATIVE-SCREEN-SHARING.md.

### December 9: focused sign-in recovery experiment

Alpha16 adds an optional package for the unprivileged SDDM Wayland launcher,
preserving Debian's original through dpkg-divert and restoring it on removal.
It corrects child failure status without modifying PAM or the root daemon. Real
greeter/compositor crash recovery and subsequent password login now pass in the
VM. Normal session completion and removal/reinstall were tested separately.
The theme's steady caret also removes measured idle redraw work. See the alpha16
verification section and NATIVE-GREETER-RECOVERY.md for exact limits. Persistent
failure retry policy and the version-pinned helper's future security maintenance
remain blockers; GDM/GNOME are not retired by this experiment.

### December 9: independent sign-in prototype and failed recovery gate

Alpha15 adds an original SDDM theme as an optional package. The maintained Debian
backend owns PAM/logind/keyring integration; the theme supplies presentation only.
Weston hosts its unprivileged Wayland greeter and stops for the native Wayfire
desktop. Real login, logout, session selection, keyring, polkit, portals, restart
and missing-theme fallback were exercised. A greeter SIGKILL did not recover:
the upstream unprivileged helper collapses the child crash into successful exit.
This blocks retirement of GDM, which was restored as default. See NATIVE-GREETER.md
and the alpha15 verification section for evidence and coverage limits. A narrowly
scoped process-supervision fix is evaluated separately; no PAM fork is proposed.

### December 9: native lock and login boundary

Alpha14 replaces the native session's stock locker presentation with the original
SaffronCore clock/greeting/password design. It builds pinned Swaylock 1.8.2,
retaining its password buffer, PAM helper and Wayland lock handling. The small
integration patch gates explicit unlock on PAM success, reports compositor
readiness to a session-owned systemd service, and adds bounded crash recovery.
Home remains the only customization app. See NATIVE-AUTHENTICATION.md and the
alpha14 verification section for precise source, tests and limitations.

The initial greeter is a separate boundary. GDM is still installed/default.
Read-only evaluation compared greetd/gtkgreet and SDDM. The pinned gtkgreet 0.8
frontend uses fixed-size password messages and synchronous protocol reads;
improving its presentation would also require reviewing those authentication-UI
paths. SDDM permits an original Qt Quick theme over its established PAM/logind
backend, avoiding a new credential protocol. Its Debian 13 Wayland greeter mode
is documented as experimental, and its pinned Wayland keyboard backend does not
expose keyboard-layout/Caps Lock controls. Those are acceptance constraints,
not reasons to silently claim a complete replacement. No new manager was made
default or installed as part of alpha14. Native greeter work remains a separate,
reversible development stage before any GDM/GNOME dependency removal.

Reviewed the repository's AGENTS, README, GPL license, all version and verification
records, release acceptance, boot policy, design/package/API documentation,
security, artwork and corresponding-source notices, updater/recovery instructions,
and screenshot galleries. Historical reports describe their original payloads;
they are not test results for this branch. Current release evidence is
`VERIFICATION-2.1.0.md`. Some older index pages still describe Version One.

Inspected the desktop extension modules, GTK Home and its lazy page navigation,
device-settings directory, accounts/security/hardware helpers, shared styling,
Ask and Notes, package split, version synchronization and VM/test tooling.

## Reuse boundaries

| Component | Existing implementation | Migration |
| --- | --- | --- |
| Home | Python, GTK 4, libadwaita; 13 lazy pages | Retain the application and page structure. Replace service adapters incrementally. |
| Device settings | 27 links into 23 GNOME Settings panels | Display/input settings require Mutter. Links alone are not native settings support. Integrate native services inside Home before parity. |
| Notes and Tasks | GTK 4, private atomic JSON storage | Reuse unchanged; preserve files and permissions. |
| Ask | GTK 4 and local search; explicit browser web searches | Reuse. Route desktop actions through a session backend. |
| Artwork, fonts, icons | Original SaffronCore assets, Inter and documented theme fallbacks | Reuse existing assets and notices. No redesign or replacement. |
| Productivity API | Bounded, sender-owned D-Bus activities; MPRIS | Preserve protocol and ownership/rate limits; port renderer and bus host. |
| Shelf and App Library | GNOME St/Clutter widgets, Shell.AppSystem and favorites | Reuse ordering/search concepts and user preferences; replace view/window adapters. |
| Spaces | GNOME overview, Meta workspaces and private SwipeTracker | Use compositor workspace/overview primitives, then refine continuous gestures. |
| Notifications | GNOME MessageTray and calendar history | Transitional established notification daemon; later native presentation with the same actions and bounded history. |
| Authentication | GNOME GDM/PolkitDialog wrappers around PAM/polkit | Keep GDM login. Use established PAM locker and polkit agent in native session; never capture credentials in the shell. |
| Updates/recovery | Signed HTTPS text catalog, APT and explicit offline restart | Preserve unchanged. Never change firmware or boot order from desktop packages. |

The extension imports `St`, `Clutter`, `Meta`, `Shell` and private
`resource:///org/gnome/shell/ui/` modules. These rendering and window-management
objects cannot run as a standalone Wayland client. Pure layout/search logic,
the activity contract, standard D-Bus interfaces and shared assets can carry over.
The first native session remains dependent on installed 2.1 applications and their
schemas. Removing those packaging dependencies is a separate, tested stage.

The user's subsequent direction is to use SaffronCore's own Spaces and App
Library rather than the GNOME overview. The native adapter therefore presents
its own window/workspace UI and uses compositor IPC for activation and switching.
No GNOME vertical overview gesture is mapped. The GNOME fallback is retained,
not stripped while the native desktop still lacks feature parity.

## Compositor decision: provisional Wayfire

| Candidate | Fit | Cost/limitation |
| --- | --- | --- |
| Wayfire / wlroots | Stacking windows, plugin architecture, continuous workspace swipes, overview, XWayland, layer-shell, Debian package | Plugin/API version sensitivity; overview gestures and security need dedicated tests. |
| labwc / wlroots | Small stacking compositor with standard Wayland protocols | More custom workspace animation/overview work to retain SaffronCore interaction. |
| libweston | Established compositor library and input/output support | Requires considerably more shell/window-manager and gesture implementation; unstable library API. |

Use Debian 13's Wayfire 0.9.0-5 for the first disposable prototype. GTK 4 layer-shell
1.0.4-2 allows desktop surfaces to share the existing GTK application stack.
Do not fork the compositor initially. Keep the choice reversible if security,
gesture, accessibility or multi-monitor acceptance fails. No accelerated GPU,
battery or physical touchpad performance claim is established by this selection.

Primary references checked during the audit:

- [Wayfire 0.9 features and session-lock plugin](https://wayfire.org/2024/08/23/Wayfire-0-9.html)
- [Wayfire 0.9 continuous workspace swipe implementation](https://github.com/WayfireWM/wayfire/blob/v0.9.0/plugins/single_plugins/vswipe.cpp)
- [Debian Wayfire package](https://packages.debian.org/trixie/wayfire)
- [GTK 4 layer-shell](https://github.com/wmww/gtk4-layer-shell)
- [labwc](https://labwc.github.io/)
- [libweston](https://wayland.pages.freedesktop.org/weston/toc/libweston.html)
- [Desktop-specific portal selection](https://flatpak.github.io/xdg-desktop-portal/docs/portals.conf.html)

## Performance evidence and limitations

Before installing native dependencies, recorded three 10-second idle samples on
the unmodified 2.1.0 GNOME login using `tests/native-idle.py`. Raw evidence lives
beside this checkout in `../evidence/gnome-idle.json`. The VM has 4 vCPUs, 6 GiB RAM,
VirtIO software graphics and Secure Boot. Compare the native session in the same
VM with the same sample tool and no open applications. Account PSS includes the
session's services, not only its compositor. A smaller incomplete prototype is
not a feature-equivalent performance win.

An earlier local 2.1.0 profiling run found full-resolution SVG previews blocking
Home's Appearance page for about 2.38 seconds and retained page memory growing
to about 607 MiB PSS. Shelf state changes rebuilt hidden menus unnecessarily.
These findings justify targeted fixes, not rewriting Home or claiming GNOME is
inherently slow. The separate abandoned 2.1.1 experiment is not a release and
does not alter the 2.1 baseline. Animation frame timing, physical touchpad latency,
multi-monitor, battery, suspend/resume and login timing remain open measurements.

## Follow-up inspection at the first checkpoint

Native wallpaper rasterization is sized to the monitor and skips unchanged
geometry, but still executes synchronously in `shell.py:render_backgrounds`.
Measure wallpaper changes and display hotplug at high resolutions before the
next performance claim; consider the bounded asynchronous preview approach
already used in Home if those operations block the shell. This is a code-review
finding, not a measured latency regression.

December 6 follow-up: the visible wallpaper path did block the UI for roughly
150 ms in this VM. Bounded asynchronous decoding now reduces that measured gap
to roughly 24 ms; details and limits are in the verification record. A separate
software-renderer synchronization module addresses reproduced stale wallpaper
regions on llvmpipe without adding a hook to hardware renderers. This local
module is original GPL-3.0-or-later code; the upstream lock backport retains MIT
licensing and its source/provenance files. Both sources and licenses ship in the
development package. Wayfire 0.9 has no equivalent configuration option; the
[later upstream workaround metadata](https://github.com/WayfireWM/wayfire/blob/d39902379c5737eebe1dc3a830659fa3f0fa22e0/metadata/workarounds.xml)
documents a force-frame-sync setting, but that newer compositor is not silently
substituted for Debian's tested ABI.

Portal tests passed in the native session. Also cover rapid GNOME/native session
switches before acceptance: importing the new activation environment does not
by itself prove that an already-running user service picked up new portal
routing. Preserve other simultaneous sessions when designing any restart policy.
This lifecycle case remains an explicit test requirement, not a diagnosed bug.

## Native Home sound adapter — December 6

Home imports the optional Sound dialog only in the native session. It uses the
existing PipeWire/PulseAudio service through `pactl`, with `wpctl` as an independent
QA observer; it does not create a second audio daemon or privileged helper.
GNOME's Sound panel remains the existing fallback in the GNOME session.

Three asynchronous queries discover defaults, outputs and inputs when opened.
`pactl subscribe` coalesces relevant device/server events; there is no idle
device-list polling. The monitor and all requests stop when the dialog closes.
The shared process adapter reads stdout/stderr incrementally, caps bytes before
accumulation, limits concurrency to four, uses a fixed locale and kills/reaps
timed-out or cancelled children. Audio queries allow 512 KiB each; rendered lists
are limited to 32 devices, 32 volume channels and 16 connectors per device.

Actions use argument arrays and validated device IDs/connector names, with at
most eight pending action categories and the latest slider value per category.
Service disconnection invalidates pending work so stale IDs are not replayed
after reconnecting. Volume adjustment preserves the existing per-channel ratio.
Changing a default device does not promise to reroute every running application;
the session manager and applications retain routing policy. Hardware connectors,
Bluetooth profiles, per-application mixing and microphone quality still require
additional implementation or physical acceptance where appropriate.

## Native Home typing adapter — December 6, alpha9 development

Home's Keyboard entry opens a native dialog for repeat enablement, delay and
interval, with a local test field and the existing desktop shortcut reference.
The session translates `org.gnome.desktop.peripherals.keyboard` into Wayfire's
`kb_repeat_delay` and integer `kb_repeat_rate`, updating on settings changes.
The existing schema shares preferences with the fallback; GNOME Settings and
GNOME Shell are not involved in the native control path. Disabled repeat sends
rate zero. Conversion rounds milliseconds to integer repeats per second; sub-Hz
repeat intervals are limited to one repeat per second by this protocol mapping.
Unsigned saved delay values are bounded to Wayfire's signed integer limit.

Opening the dialog does not save defaults over unusual existing values. It
follows external preference/writability changes and disconnects bindings and
handlers on close. The test field is not saved and is cleared on close. No new
resident process, polling loop, privilege rule or dependency is added. Layout
editing, custom shortcut editing and broader accessibility remain separate work;
the dialog identifies that preview limitation and preserves existing sources.

The actual keyboard search path exposed an existing directory issue: Bluetooth
matched first because its description contains “keyboards”. Enter now filters
the current query synchronously, then prioritizes exact/prefix/title matches over
description matches. This shared Home improvement also applies in GNOME.

Reference: [Wayfire 0.9 input metadata](https://github.com/WayfireWM/wayfire/blob/v0.9.0/metadata/input.xml).
Real typing, installed UI, preference preservation and fallback verification
belong in the version's verification record, not this design description.

## Native Home power adapter — December 6

Home reuses Control Center's UPower and power-profiles adapters, with audio and
NetworkManager discovery disabled for this view. These are event-driven D-Bus
proxies; closing the dialog disconnects handlers and cancels pending requests.
Profile changes have one request in flight and at most one latest pending choice.
No privileged helper, policy exception, automatic CPU tuning or firmware write
is introduced. Debian's installed power-profiles-daemon 0.30 exposes the tested
`net.hadess.PowerProfiles` alias; its polkit policy permits active local sessions
and denies inactive callers. Test changes from a real active session, not only a
remote `runuser` process.

The view follows the service's advertised profiles, active profile and degradation
reason. It does not invent Performance mode on unsupported hardware. Reference:
[Power Profiles API](https://upower.pages.freedesktop.org/power-profiles-daemon/gdbus-org.freedesktop.UPower.PowerProfiles.html)
and [UPower device properties](https://upower.freedesktop.org/docs/Device.html).
The Shell honors the existing battery-percentage preference. Native Home labels
its current inactivity behavior as locking, not display power-off. Brightness,
display power management, suspend policy and physical battery acceptance remain
later work; the existing GNOME fallback paths remain intact.

Alpha8 distinguishes unavailable UPower data from a service that reports no
battery. Availability requires a current service owner and usable properties;
missing/non-finite charge values do not become 0% or a formatter crash. Home,
Control Center and the Shelf use that same state. Neither an absent battery nor
an unavailable service is treated as proof of AC power. Service owner/property
signals drive recovery; no polling, privileged helper or new background service
is added. The VM can exercise actual UPower disappearance and return, but it does
not certify physical charging, discharge estimates or battery hotplug.

Refreshing while UPower was disabled exposed a second path: failed automatic
activation prevented proxy construction, leaving no owner watch for recovery.
After one activation failure, the adapter now makes one passive proxy attempt
using Gio's `DO_NOT_AUTO_START_AT_CONSTRUCTION`. It retains ordinary activation
on first use, observes a later owner without polling, and cancels on close.
This also applies to the existing power-profiles proxy. Home's status text uses
the same scoped contrast treatment as its native Ethernet dialog.
Reference: [Gio proxy construction flags](https://docs.gtk.org/gio/flags.DBusProxyFlags.html).

## Native notification-service ownership — December 6

Alpha6 exposed two notification startup paths: Debian's enabled `mako.service`
was pulled into `graphical-session.target`, while the native supervisor launched
another mako process. One lost the notification bus name. Alpha7 gives the native
target a required, session-scoped notification service and removes that manual
launch. Its conflict with `mako.service` is temporary service state, not a mask,
enable/disable operation or replacement of Debian's unit. GNOME remains available.

Two `Type=dbus` units cannot reserve the same bus name in systemd, even with a
conflict. The native unit therefore uses `Type=exec` and a short-lived
`ExecStartPost` readiness check. It waits at most five seconds for the standard
notification name, verifies that its actual owner PID equals the service's
`MAINPID`, and refuses an unrelated owner. Startup is bounded by the unit's
eight-second deadline. The helper exits; it is not an idle background process.

The supervisor watches service state through a private systemd D-Bus
subscription, without polling. Normal reloads retain the session. A user-manager
reexecution has an eight-second reconnection window; systemd can preserve the
subscription, so only its precise `AlreadySubscribed` response is accepted.
Service failure retains the existing prototype policy of ending the native
session and returning to sign-in. It is not silently restarted with lost history
or Focus state. Native startup checks the actual logind session before changing
shared activation environment. Concurrent same-user graphical sessions remain
unsupported rather than having their services changed.

The real masked-service test also exposed an earlier registration gap: GDM
reported that the session had never registered, and its reused greeter no longer
accepted password input. Registration moves from the completed GTK shell to the
startup supervisor, after it confirms a responsive Wayland compositor and an
exclusive authenticated graphical login. This announces compositor takeover
before required services start; it does not declare all desktop features ready.
The failure policy still terminates the compositor. Tests must prove that a new
password login works afterward, not merely that a greeter image is visible.
Failures before the compositor/startup supervisor runs remain a separate recovery
gate. The existing `X-GDM-SessionRegisters=true` desktop entry is retained.
See [GDM's registration protocol](https://lists.gnome.org/archives/commits-list/2019-May/msg02733.html)
and [GDM 48 manager implementation](https://github.com/GNOME/gdm/blob/48.0/daemon/gdm-manager.c).

Real staged tests and installed-session results, including failures discovered
during implementation, are recorded in `VERIFICATION-2.2.0-native.md`.
References: [systemd service activation](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html),
[control-process MAINPID](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html#%24MAINPID),
[unit conflicts and ordering](https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html),
[systemd D-Bus subscriptions](https://www.freedesktop.org/software/systemd/man/latest/org.freedesktop.systemd1.html).

## Native appearance portal — December 6

The alpha4 native session exposed the saved `orange` accent only as a GNOME
string setting. Libadwaita 1.7.6 used blue because GTK portal 1.15.3 did not expose
the standardized RGB accent. The alpha5 adapter supplies just that missing key.
The native portal configuration selects `saffroncore;gtk` for Settings; portal
1.20.3 merges their namespaces and tries the next backend for unknown keys.
Fonts, light/dark preferences, contrast, animation settings and fontconfig
notifications remain GTK's responsibility. File selection and wlr screen capture
keep their existing routes; GNOME's portal configuration is not modified.

The new service is D-Bus activated, unprivileged and uses only Gio/GLib. It
subscribes to the existing accent preference without polling or writing it.
Requests above 16 KiB are rejected before unpacking; replies contain at most one
RGB tuple. It does not proxy arbitrary settings, read credentials or import GTK.
The nine numeric colors come from libadwaita's documented public enum values;
no theme, artwork or upstream implementation is copied. The test compares every
value against the installed public API and checks live frontend/client signals.

References: [Settings backend specification](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.impl.portal.Settings.html),
[portal configuration](https://flatpak.github.io/xdg-desktop-portal/docs/portals.conf.html),
[1.20.3 settings merge implementation](https://github.com/flatpak/xdg-desktop-portal/blob/1.20.3/src/settings.c),
[AdwAccentColor API](https://gnome.pages.gitlab.gnome.org/libadwaita/doc/1.7/enum.AccentColor.html).

Home retains its existing appearance page, fonts, presets and accent selector.
In the native session it does not offer GNOME-only blur/extension controls or
the old broad GNOME appearance reset. These remain available in the fallback.
The native Shelf uses existing clock/date/weekday and calendar-week preferences.
Native blur, full Qt appearance and sandboxed application acceptance remain
separate work; this adapter alone does not establish complete visual parity.

The actual native-to-GNOME test found that the portal frontend kept the previous
native display/routing environment. Importing environment variables alone was
not sufficient. Native startup now manages the established user
`graphical-session.target`, which already owns Debian's portal providers through
`PartOf`. Its own `saffroncore-native-session.target` pulls in that passive target
through `BindsTo`, following the [systemd session model](https://www.freedesktop.org/software/systemd/man/latest/systemd.special.html#graphical-session.target).
It stops stale graphical services before starting the native target and stops
the target when the native session ends. The SaffronCore Settings backend has
the same service lifecycle. There is no global portal-configuration replacement.

Before changing the target, the helper asks logind for the calling process's
actual session and checks for other same-user graphical logins. It leaves shared
services untouched if another graphical login exists or the check fails, and
rechecks during shutdown. Queries and systemctl waits are bounded. Concurrent
desktops on one user's shared bus still cannot promise independent portal
routing; sign out of the other desktop for full integration. This policy needs
additional simultaneous-login and multi-seat acceptance before production.

## Native Home Ethernet adapter — December 6, alpha6 development

Home's Network & VPN entry gains an Ethernet dialog using the already-required
libnm 1.52 client. Opening it only observes NetworkManager. It displays current
addresses, gateways, DNS, link speed and saved connections without reading
secrets or changing connection settings. Connect activates a compatible saved
plain Ethernet profile; Disconnect requires confirmation tied to the same
adapter and active connection UUID. Enterprise authentication and advanced
VPN/DNS/profile editing retain an explicit link to NetworkManager's portable
`nm-connection-editor`, already present in the base. Its package is an explicit
transitional dependency; it is not another Home or a mandatory application store.
Wi-Fi setup is still on its existing path. This is incremental, not full parity.

The on-demand client coalesces service events with an 80 ms one-shot source.
Rendering is capped at 32 Ethernet adapters, 32 profiles per adapter and eight
addresses/DNS entries per IP family. Only cached device/IP/profile objects are watched;
there is no idle discovery polling or additional daemon. One action may be in
flight, with a 45-second deadline. Completion follows actual device state, not
just acceptance of an activation request. Closing cancels local callbacks and
disconnects signal handlers; it does not undo a change already accepted by
NetworkManager. Permission decisions remain with NetworkManager and polkit.

Early real-libnm inspection caught two overloaded methods: `NMDevice.get_path`
is a hardware path, and `NMDevice.disconnect` is a network action. The adapter
now explicitly uses `NM.Object.get_path` for object identity and GObject's signal
disconnection API for cleanup. A QA file initially named `inspect.py` also
shadowed Python's standard library; that diagnostic filename was corrected.
The visible advanced-link test found GNOME Control Center refuses the native
desktop. The native network link now uses the supported connection editor;
unported GNOME panels still require the GNOME login fallback. No desktop identity
is spoofed to bypass that restriction. Scoped native-dialog text styling removes
the double dimming inherited from Home and libadwaita.
An actual temporary-profile rename initially stayed stale until Refresh. The
adapter now observes the bounded profiles' `changed` signal as well as device
and IP properties, using the same coalesced rendering path.

References: [libnm client activation](https://networkmanager.dev/docs/libnm/latest/NMClient.html#nm-client-activate-connection-async)
and [device disconnection](https://networkmanager.dev/docs/libnm/latest/NMDevice.html#nm-device-disconnect-async).
Actual package, UI, service-failure and data-preservation results belong in the
version's verification record; this design note does not certify those gates.

## Flatpak default and user control — December 8, alpha10

Debian's Flatpak is already a native-session dependency. The resumed VM had no
configured repositories. The native package now supplies the official Flathub
descriptor and verification key as one `/etc/flatpak/remotes.d` Debian conffile.
There is no post-install download, app installation, storefront dependency,
repository-reset service or update timer. Flatpak's own applied-remotes record
preserves explicit remote removal. Existing remote URLs and disabled state are
not overwritten by a replaced default descriptor. Local conffile edits/deletion
follow dpkg's standard preservation rules. APT and native `.deb` remain intact.

An actual offline test against Flatpak 1.16.6 found that a same-name descriptor
in `/usr/share/flatpak/remotes.d` overrides one in `/etc/flatpak/remotes.d` on
initial registration. This is contrary to the documented precedence: the
implementation scans configuration first and inserts data-directory entries
second into the same table. Shipping only the `/etc` conffile avoids that
conflict without patching Flatpak or introducing another background helper.
The isolated tests use the real CLI and repositories with networking disabled;
installed-conffile and sandbox workflows are recorded separately in verification.

The updater's help now directs Flatpak users to `flatpak update` or their
preferred application manager. It does not assume GNOME Software is installed.
The GNOME fallback image still contains its original manager; a future native
image's package selection remains an explicit gate rather than removing useful
fallback components during this incremental package upgrade.

See [application instructions and metadata provenance](NATIVE-APPLICATIONS.md),
[Debian's remote configuration manual](https://manpages.debian.org/trixie/flatpak/flatpak-remote.5.en.html)
and [Flatpak 1.16.6 repository implementation](https://github.com/flatpak/flatpak/blob/1.16.6/common/flatpak-dir.c).

The first real Flatpak installation exposed a second integration issue: the
App Library selected the exported Text Editor entry, but D-Bus still activated
Debian's same-ID copy. Both the shell and bus already had correct data paths.
An explicit QA-only `ReloadConfig` made the same library action launch the
sandbox, confirming stale service discovery. The native launcher now makes an
in-memory copy of a Flatpak desktop entry and disables only its D-Bus activation
flag. GIO executes its unchanged exported command, including Flatpak branch,
architecture and file-forwarding arguments. The file is read with a 1 MiB bound;
invalid entries are logged without ending the desktop. Other applications keep
normal D-Bus activation. No desktop file, bus configuration or permission is
rewritten, and no helper daemon, polling or bus restart is introduced.
An existing same-ID window is still focused instead of launching a duplicate.
File-manager/default-handler launches outside this shell retain their existing
behavior; this does not promise simultaneous independent instances of same-ID
APT and Flatpak applications.

References: [Flatpak export conventions](https://docs.flatpak.org/en/latest/conventions.html),
[upstream service-discovery issue](https://github.com/flatpak/flatpak/issues/3342)
and [GIO D-Bus launching behavior](https://gnome.pages.gitlab.gnome.org/gtk/gio-unix/method.DesktopAppInfo.launch_uris_as_manager.html).

## Native Home keyboard layouts — December 8, alpha11 development

The existing Keyboard dialog gains searchable layout and variant selectors.
They read Debian's installed `xkb-data` evdev catalog rather than adding a new
keyboard database or GNOME settings process. The catalog is loaded once per
Home process, with a 4 MiB read limit, 4096-definition bound and validated IDs.
Only layouts with an installed symbols file are offered; the catalog's generic
user-defined `custom` entry is absent unless its file actually exists.

Changes use the existing `org.gnome.desktop.input-sources` preferences and the
session's established Wayfire config adapter. Choosing an existing secondary
XKB source swaps it with the primary; choosing a new one replaces only the
primary. Non-XKB input methods, other sources and XKB options are preserved.
Unknown existing layouts/variants remain visible and are never rewritten on
open. The native preview still does not implement input-method composition or
custom shortcut editing; those remain replacement gates before GNOME removal.

Preference signals coalesce into one idle callback, with no polling. Replacing
a combo model inside its own selection callback caused a real GTK crash during
initial testing. Deferring updates and retaining unchanged models avoids that
reentrant mutation. Cleanup cancels pending work and disconnects settings
handlers. Search explicitly uses a GTK string-property expression; without it
the initial popup accepted search text without filtering choices. These defects
were found before freezing the package; verification records their tests.

The explicit `xkb-data` dependency retains Debian's copyright/source coverage.
The installed definitions are read, not copied into SaffronCore's source or
relicensed. The UI uses native Adw ComboRow accessibility and keyboard handling;
full screen-reader acceptance is still pending.
See [ComboRow's documented model/search API](https://gnome.pages.gitlab.gnome.org/libadwaita/doc/1.7/class.ComboRow.html)
and the installed `/usr/share/doc/xkb-data/copyright`.

[GNOME retirement](NATIVE-GNOME-RETIREMENT.md) records the user's conditional
removal authorization and the actual APT dependency simulation. No GNOME
package is removed in alpha11; the current dependency graph would remove Home,
the native session and GDM too. Resolve that boundary and the remaining native
settings/login acceptance before the removal migration. No optimization gain is
claimed from inactive-package removal or from this settings change alone.

## Desktop battery indicators and Home responsiveness — December 8, alpha11

Home remains the single Settings application. Control Center's settings button
opens it; keyboard layouts are added to its existing Keyboard dialog. No second
configuration application is introduced. Native Wi-Fi connection setup,
Bluetooth, displays, users, privacy and other missing panels still need work;
the visible preview guidance and GNOME fallback remain until that parity exists.

Shelf and Home Power controls now hide battery icons and the percentage option
when UPower confirms that no system battery exists. A missing UPower service
remains an explicit unavailable state, not proof that a laptop is a desktop.
The saved percentage preference is retained across absence, service failure
and recovery. Other power controls remain usable on desktops. The implementation
uses existing event-driven service state, with no hardware polling added.

Profiling found two local subprocess reads on Home's update-page construction
path. Installed version and saved update status now load in one bounded worker;
each read has a five-second subprocess deadline. GTK updates return through its
main loop. A generation counter prevents the older startup status from replacing
a later check, source edit or action result. No feed is checked by opening the
page, and no candidate, installation or restart is authorized by this read.
Update operation timeouts and authorization remain unchanged.

Three alternating runs against the old and new installed-page logic in the
same VM measured median construction at 42.10 ms and 5.39 ms respectively with
imports already loaded. This isolates a specific UI-thread cost. End-to-end
first-use latency includes imports/rendering, and no whole-desktop, physical
frame-timing or battery improvement is inferred. The verification record
distinguishes real local/HTTPS checks from controlled UI backend fixtures.

## Native display controls — December 9, alpha12

Home's Displays entry now uses the compositor's output-management protocol
through Debian's wlr-randr instead of GNOME Control Center in the native session.
The existing GNOME route remains available in the fallback session. The bounded
adapter supports advertised modes, scaling, orientation, disabling an additional
monitor and contiguous monitor arrangement. A separate preview guardian restores
unconfirmed settings if Home closes/crashes or the confirmation times out.
Only explicit Keep persists the per-user configuration; restoration checks the
monitor identity at login. See [display architecture and limitations](NATIVE-DISPLAYS.md).

Real virtual-monitor tests exposed and fixed a Productivity Bar lifecycle race:
a pending callback could reshow a monitor's already-destroyed layer window.
Rendering now checks the monitor's validity, and cleanup is idempotent. Final
installed tests include repeated hotplug, GTK display controls, real Home-crash
rollback, locked-session rejection and saved-scale restoration after Secure Boot
restart. This is not physical docking or all-GPU certification.

The laptop battery requirement was checked against a QA-only emulated ACPI
battery through the real kernel and UPower, including Home's visible percentage
switch and service failure/recovery. The icon remains present on a laptop even
when percentage text is disabled. Returning to the ordinary battery-free VM
boot profile hides battery-only controls again. The fixture is never packaged.
Wi-Fi setup, Bluetooth and other native settings/compatibility gates still remain;
this checkpoint does not retire GNOME or change either public release feed.

## Native Wi-Fi and network credentials — December 9, alpha13

The next checkpoint adds native Wi-Fi selection inside Home, reached directly
from Control Center. The bounded asynchronous libnm adapter supports nearby and
saved networks, searching, radio control, scans, disconnect and confirmed Forget.
Real NetworkManager authorization and the established secret-agent/keyring path
are retained. The native target owns the password agent, with bounded crash
restart and a clean stop when leaving for the GNOME fallback. Home does not
receive or store network credentials. See [network architecture](NATIVE-NETWORK.md).

Real isolated kernel radios in the disposable Secure Boot VM tested WPA2, WPA3
SAE, Enhanced Open/OWE and open networks, DHCP, keyring reuse, password cancellation,
Forget, network switching and agent/service failure recovery. The installed
alpha12-to-alpha13 upgrade preserved original network profiles, account/data
fixtures and EFI/Boot variables. The QA AP, profiles, keyring secrets and extra
hostapd/iw tools were removed afterward. These results cover software behavior,
not physical Wi-Fi firmware/range, roaming or suspend. Enterprise, hidden-network
and advanced IP/profile setup retain the NetworkManager editor through Home;
Bluetooth and other settings/compatibility gates remain. No GNOME removal or
public feed/OTA/ISO publication is part of this checkpoint.

## Native date and time — December 9, alpha20

Home routes Date & time to an original native panel over systemd-timedated.
The existing service/polkit own clock writes and authorization. On-demand reads,
property signals, bounded calls and explicit confirmation replace another GNOME
Control Center route. Shared clock preferences are preserved. The Shell now
refreshes libc's time zone on atomic /etc/localtime replacement. See NATIVE-TIME.md
and the versioned verification record for real UI/authentication/provider tests,
restored QA state and limits. Native settings parity is still incomplete; this
does not remove GNOME or alter public update feeds.
