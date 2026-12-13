# Native screen-sharing consent

Alpha17 replaces the native session's slurp-only output selection with an original
GTK 4/libadwaita SaffronCore permission window. The existing Debian
xdg-desktop-portal-wlr and PipeWire services still own capture and the portal
protocol. No new capture daemon or persistent permission database is introduced.

The explicit dmenu chooser contract supplies output identifiers on stdin and
accepts one valid identifier on stdout. Cancel, Escape, closing the window,
timeout, lost portal service, invalid input or unavailable/locked compositor
produce no output. There is no arbitrary-display fallback. Input is bounded to
16 KiB, 32 names and two seconds; the consent window expires after two minutes.
The runtime directory/socket are validated as this user's private native session.
A private nonblocking file lock admits one chooser per user at a time.

The window lists only offered identifiers that match live GDK monitors. Selection
is revalidated after the user chooses Share and after an asynchronous read-only
compositor lock-state check. Hotplug updates the visible list; a removed selected
display is not silently substituted. No screenshots/thumbnails are taken before
consent. The window uses existing branding, respects the desktop light/dark style
and provides keyboard selection, Cancel and Escape. It does not install a store,
separate settings application or new network dependency.

The display rows use explicit grouped choices instead of GTK's automatic list
selection. With several displays, none is selected initially. Removing a selected
display clears the choice and disables Share; keyboard focus must not substitute
another display. With one display at first opening it is selected, but the user
must still press Share. The list has bounded scrolling for larger configurations.

The chooser API does not supply a verified requesting-app identity. The window
therefore does not invent one. This limitation needs a fuller portal integration
before claiming parity with identity-aware system permission dialogs. Stop an
accepted share through the requesting application; a native persistent sharing
indicator/stop control is still future work. Existing portal permissions, capture
compatibility and sandbox boundaries remain owned by their upstream services.

The lock-state check is a read-only precondition, not an atomic authorization
transaction with the capture backend. It does not revoke an already accepted
stream. The compositor and backend must continue enforcing lock-screen privacy.
The simple chooser contract also does not identify the individual requester's
lifetime: if that app exits while the backend waits, the unconfirmed prompt may
remain until cancellation or its two-minute deadline. It never grants by timeout.

An initial granted-stream test timed out waiting for its first idle frame. Capture
worked after visible damage, then both the old selector and this prompt captured
an idle frame after portal restart. Five further consecutive idle captures passed
with the packaged services. This records an intermittent observation, not a
proven cause/fix or general reliability claim. Physical GPUs, application-specific
capture compatibility, screen readers and the persistent sharing indicator remain
acceptance work. Logs also retain existing public portal GLib warnings for review.

Source: `share_picker.py` in the native package. No upstream chooser UI or artwork
is copied. Contract reviewed against the installed Debian 13 backend and its
[configuration manual](https://manpages.debian.org/trixie/xdg-desktop-portal-wlr/xdg-desktop-portal-wlr.5.en.html).
Installed real cancellation, frame capture and lifecycle results belong in the
alpha17 verification record; design alone is not acceptance.
