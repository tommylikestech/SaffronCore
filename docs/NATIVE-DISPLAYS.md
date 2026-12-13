# Display settings in the native session

Open **SaffronCore Home → Device settings → Displays**, or search Home for
“display”. The native panel controls the active Wayland session; the GNOME
fallback keeps its existing display settings.

Choose a monitor, its reported resolution and refresh rate, scale and
orientation. With multiple monitors, place one beside another or enter logical
coordinates. Their edges must touch, and they cannot overlap. Keep at least one
monitor enabled. When two monitors are adjacent, changing the first monitor's
size also adjusts its neighbour's position. **Automatic layout** offers a
horizontal layout using reported preferred modes; it does not immediately apply.

**Preview changes** applies the proposed configuration. Choose **Keep** within
20 seconds to remember it. Revert, timeout, closing the panel or losing the Home
process restores the previous configuration. A separate, short-lived process
owns that recovery timer. It also rejects confirmation while the desktop is
locked or after the monitor configuration changes. This does not protect against
power loss, a compositor/kernel crash or forcibly killing the recovery process.

Only confirmed settings are saved to
`~/.config/saffroncore/native-displays.json` (or the user's `XDG_CONFIG_HOME`).
The file has private permissions and is replaced atomically. Unknown fields are
retained; unreadable, unsupported and non-regular files are preserved. Reading
the file is bounded, including if it was replaced with a named pipe. Settings
are restored at native login only when the connected monitor identities match.
An unsuccessful restore is logged and the desktop continues with recovery/default
settings. `SAFFRONCORE_SKIP_DISPLAY_SETTINGS=1` skips restoration when deliberately
launching the native session for troubleshooting.

No administrator password is needed to configure displays in the current
unlocked desktop. There are no firmware, bootloader, account or system-wide
configuration writes. The user's ordinary Wayfire configuration is untouched.

## Implementation and limits

The panel uses Debian's `wlr-randr` through argument arrays and the compositor's
Wayland output-management protocol. Requests are bounded, tested with `--dryrun`
and checked against the applied result. Saved topology and a fresh baseline
prevent applying stale requests to a replaced monitor. An exclusive per-session
lock prevents overlapping preview timers. GTK monitor events refresh the panel;
there is no permanent display polling process.

This preview retains one confirmed topology, not separate docking profiles.
Mirroring, HDR, color-profile management and adaptive-sync controls are not
implemented. It preserves the existing adaptive-sync state. No arbitrary user
modelines are accepted. A virtual output may report a current size without a
refresh rate; only that reported size is used. If a disabled output reports no
modes, Home explains that it cannot be enabled and asks for reconnection/refresh.

The VM tests cover scaling, modes, rotation, real Wayfire virtual-output hotplug,
monitor disable/re-enable, confirmation, timeout, Home process loss, locking and
file handling. Virtual monitors do not certify physical docks, GPU drivers,
fractional-scaling quality, every refresh rate or multi-monitor suspend/resume.
See [the verification record](VERIFICATION-2.2.0-native.md) for exact tested bytes
and remaining release gates.

Protocol/tool references: [Debian wlr-randr manual](https://manpages.debian.org/trixie/wlr-randr/wlr-randr.1.en.html),
[Wayfire 0.9 output layout](https://github.com/WayfireWM/wayfire/blob/v0.9.0/src/core/output-layout.cpp),
[GDK monitor validity](https://docs.gtk.org/gdk4/method.Monitor.is_valid.html).
These are runtime interfaces; no third-party source or artwork was copied into
the display panel. Debian supplies wlr-randr with its package copyright notice.
