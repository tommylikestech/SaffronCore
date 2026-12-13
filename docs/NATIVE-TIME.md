# Date and time in Home

The alpha20 candidate adds a native Home panel over Debian's existing
systemd-timedated D-Bus API. The system service and polkit retain authorization,
clock writes and time-service selection. No root helper, password transport,
policy exception, firmware operation or automatic setting change is added.
The hardware clock's existing UTC/local-time policy is never changed.

Opening the page reads bounded properties and the installed time-zone list.
Changes are explicit: time-zone selection requires Apply and confirmation;
manual date/time requires review and confirmation; the automatic-time switch
uses the installed supported time service. If none exists, the switch is disabled
with an explanation. The preview does not silently install a time daemon.

Read-only calls have five-second deadlines. Authorization/write calls have a
two-minute deadline and preserve interactive polkit prompts. While a write is
pending, the page prevents normal closure and Home holds its application lifetime
until the reply. A failed/timed-out reply does not claim a dispatched write was
rolled back; Refresh checks the actual state. Late callbacks cannot update a
closed page. The system service is allowed to exit when idle; Home does not
restart it simply because its name owner disappears.

Clock appearance reuses existing GSettings preferences. The visible clock updates
at minute boundaries and after panel actions, with no per-second repaint or
background clock helper. External clock jumps may take until the next visible
minute refresh. Property signals and explicit Refresh update system settings;
Home does not poll the service. Time zones come from the installed system list,
and standard Python zoneinfo reads Debian tzdata rather than a copied database.
The Shell watches atomic replacement of /etc/localtime, refreshes libc's cached
zone and redraws its clocks. This fixes the existing long-running Shell keeping
its login-time zone until logout. Other /etc file events are ignored; no new
periodic clock service is added. Explicit TZ environment overrides are retained.

Manual dates cover 1970–2099. Daylight-saving gaps are rejected; repeated local
times require an explicit earlier/later occurrence. There is no silent forward
normalization or assumption that every daylight-saving shift is one hour.
Setting the system clock also affects the RTC through timedated's documented API.
The review explains that incorrect time can interrupt secure connections/updates.

This is local development, not publication acceptance. Record installed UI,
authorization cancellation/success, time-zone restoration, clock-format changes,
manual-date validation, unavailable-service behavior and payload checks in the
native verification record. GNOME/GDM and public update feeds remain intact.

Reference: https://www.freedesktop.org/software/systemd/man/latest/org.freedesktop.timedate1.html

The adapters and UI are original GPL-3.0-or-later SaffronCore code. Existing Debian
systemd, polkit and tzdata notices remain installed. Their exact versions belong
in the next image's notice/corresponding-source inventory.
