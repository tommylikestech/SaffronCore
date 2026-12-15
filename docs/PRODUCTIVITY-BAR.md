# SaffronCore Productivity Bar · API 1

## Native 2.2 Beta 2

Move the pointer to the selected third of the top edge or press Super+B.
Home → Productivity Bar lets you keep it visible by turning off Auto-hide.
Use the media buttons directly. The power menu is on the Shelf.

The native desktop now implements the same API below and standard MPRIS
without GNOME Shell. Home's Ask, App Library, Control Center and Focus actions
target `org.saffroncore.Shell` in this session. The separate 2.1 Stable desktop keeps its GNOME adapter.

The native bar reuses the position, opacity, automatic hiding, artwork and off
preferences. Media capability changes disable unavailable actions. App activity
text is plain text and actions return only to their publishing connection. There
are at most 16 media proxies, eight activities, two activities per connection and
eight pending activity requests. Rendering is coalesced; media positions are not
polled. One bounded artwork helper reuses the existing PNG/JPEG decoder and
private eight-image runtime cache. Artwork is optional; the existing helper
accepts approved local files or HTTPS and does not send browser credentials.

Before accepting new activities, invoking actions or handling Home requests, the
native adapter queries read-only compositor input-inhibition state. Unknown or
unavailable state denies the request. The compositor's lock protocol and PAM
remain the security boundary; the shell does not handle passwords or unlock.

Focus shares the existing persisted deadline and banner preference with Home and
the fallback. Its native adapter changes only its own mako quiet mode and restores
the previous banner preference on expiry, unless an explicit user choice wins.
The native Notifications menu reads active messages and recent history from
mako on demand. It keeps no second database, caps displayed entries at 50 active
and 50 historical messages, and releases its rows and subscriptions when closed.
Each entry is bounded before Python decoding; messages above 32 KiB retain a
compact explanation and dismissal without loading their body or actions.
Active messages retain their app actions and Dismiss control; historical entries
are read-only because mako's action API only addresses active notifications.
Opening the menu and invoking actions require a fresh unlocked compositor state.

The current adapter refreshes on opening, on dismissal and through its Refresh
button. Mako 1.10 does not emit a new-message signal for this API, so the menu does
not yet update immediately for arrivals or show a live unread counter. There is
no idle polling. A paused/unavailable service times out rather than blocking GTK.
The expanded bar temporarily suppresses overlapping banners without changing
Focus, the user's banner preference or stored notifications. Normal presentation
returns when it collapses, unless the user's quiet setting still applies.
Animated native notification presentation remains future work. The descriptions
below refer to the established GNOME session.

The compact top bar shows the local clock, media controls, Focus, and activities from running applications. By default it leaves the top edge clear. Move the pointer to the chosen third of the top edge or press Super+B to reveal it. Turn off Auto-hide to keep it visible. Click a media track to expand previous, pause/resume and next controls. Unsupported actions are disabled according to the player’s MPRIS capabilities. Tab navigates its controls and Escape dismisses it over an app. Home → Productivity Bar offers left/center/right positioning, automatic hiding and a full off switch. Use the three-dot button to cycle through simultaneous activities. It disappears while locked, in multitasking and in fullscreen applications. Hiding the UI does not disconnect activity publishers.

Media players use the standard `org.mpris.MediaPlayer2.Player` D-Bus interface. No SaffronCore plugin is needed for a player that implements MPRIS. The bar follows title, artist and playback changes and honors the player's control capabilities. It does not download cover art or poll media players.

## Notifications in the GNOME fallback

The **Notifications** row counts messages in the desktop notification store.
Click it to open the native calendar and notification history. Scroll to older
messages, expand their actions or use Clear. This does not create another
notification database or expose history while locked.

Applications continue to use standard desktop notifications. Banners expand from
the bar’s left/center/right position, then retreat after the native timeout or
dismissal. GNOME retains notification actions, urgency, queueing, sound, Do Not
Disturb and lock-screen privacy. Notifications do not use the activity API below.

Home → Productivity Bar → **Notifications from the bar** disables this presentation.
When the bar is off, in overview or fullscreen, or a system menu is open, new
notifications use GNOME’s normal presentation. Reduced motion removes the animation.
The custom banner integration targets the shipped GNOME Shell 48.

## Application integration

Connect to the **user session bus** and keep that connection alive:

| Item | Value |
| --- | --- |
| Bus name | `org.saffroncore.Productivity` |
| Object path | `/org/saffroncore/Productivity` |
| Interface | `org.saffroncore.Productivity1` |
| Read-only property | `Version` (`u`), currently `1` |
| Method | `Publish(s id, s title, s subtitle, s icon, d progress, a{ss} actions)` |
| Method | `Withdraw(s id)` |
| Signal | `ActionInvoked(s id, s action)` |

`id` is stable within the publishing connection: 1–64 ASCII letters, digits, dots, underscores or hyphens. Title is required (up to 80 characters), subtitle may contain up to 140, and icon is a themed icon name using those same safe characters (up to 80). Fields are plain text, not markup. File paths and URLs are not accepted as icons.

Progress is `-1` for no percentage, or a finite fraction from `0` to `1`. Actions map up to two stable action IDs (up to 32 safe characters) to button labels (up to 24 characters). Publish no more than ten times per second; one update per second is usually plenty. Updates are coalesced before rendering. Limits are eight activities in total and two per connection.

The bar sends action signals **only to the original publishing connection**. The application handles the action itself. SaffronCore never executes a supplied command, embeds arbitrary HTML, or loads third-party code inside the shell. IDs are scoped to the D-Bus sender: another application cannot overwrite or withdraw your activity. Activities disappear when their connection closes. Publishing while locked returns `org.saffroncore.Productivity1.Rejected`; reconnect/publish after unlocking as appropriate. The bus name disappears when the SaffronCore extension is disabled.

This is a local integration surface, not a sandbox or a source of trusted system prompts. Application-supplied text identifies an activity, not proof of application identity. Do not request passwords or secrets through this bar.

Run `python3 examples/productivity-progress.py` inside SaffronCore to try a working progress/action example. It is explicitly demonstration progress. Actual applications should publish their real task state, handle service absence, and withdraw completed work. The example requires only `python3-gi`, already present in SaffronCore.
