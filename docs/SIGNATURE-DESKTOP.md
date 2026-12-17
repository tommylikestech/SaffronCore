# Using the SaffronCore 2.2 desktop

The 2.2 update switches an installed 2.1.0 desktop from GNOME to the native
SaffronCore desktop. Back up first. Follow START-HERE.txt for the update steps
and cancellation instructions. Choose Stable for security patches.

## Finding your way around

| Action | Shortcut |
| --- | --- |
| Open Home and settings | Super+I |
| Open Your apps | Super+A |
| Open Spaces | Super+E |
| Move between workspaces | Ctrl+Super+Left or Right |
| Open Ask SaffronCore | Super+K |
| Open Control Center | Super+S |
| Restart or Shut Down | Power icon at the right end of the Shelf, or Super+S |
| Expand the Productivity Bar | Super+B |
| Lock the session | Super+L |

Save your work before confirming a power action. Select Cancel to keep working.
If you prepared an update, it runs at the next startup. You can cancel a
scheduled update in Home before restarting.

Double-click a trusted .deb or .apk in Files to open its installer.
Review the package first. Debian packages require administrator approval.
Android support is optional and needs a one-time download.

Home is also available from the Shelf. Look under Device settings for display,
input, network, Bluetooth, audio and power controls. The Shelf shows battery
status when a battery is present. The Productivity Bar offers media controls
and a notification list. Actions depend on the sending application.

## 2.2 desktop tools

Open System Monitor from Home → About this device, or search for it in
App Library. Clock includes a calendar, timer, one-time alarm and
stopwatch. Keep Clock open for reminders. Appearance sets the shared
pointer size. Some programs need reopening to pick up the change.

In Home → Security, File Check can scan files up to 1 GiB locally. A
notification or history card opens Security. For eligible files held
under the previous limit, use **Scan now**. Open **SaffronCore Vault**
from App Library to unlock your encrypted folder. Close files and use
**Lock** in Security before leaving the computer.

## Switching apps after an upgrade

A fresh 2.2 installation already includes the new applications. An
in-place upgrade preserves installed apps until you choose to switch them.
Export calendars, contacts and online account data first. Save your work
and back up. This change removes the GNOME applications, Online Accounts,
indexing and sharing helpers in the displayed list. Calendars and alarms
are not converted. Some utilities have no direct replacement. Login,
keyring, authentication prompts and shared toolkit dependencies stay.

You need internet and administrator access for the app switch only. After
the 2.2 restart, open a terminal and run

    sudo saffroncore-switch-apps

This previews the packages. If using GNOME Console, install a replacement
with sudo apt-get install xfce4-terminal and open Xfce Terminal first.
From that terminal, run

    sudo saffroncore-switch-apps --apply

Review the APT plan. Type SWITCH to approve the listed removals. Cancel
to retain the existing apps. Restart when ready. To reinstall the removed
apps from APT, use sudo saffroncore-switch-apps --restore. This keeps new
tools and personal preferences. It cannot roll back an OS upgrade.

## Installing Android apps

Right-click a running app on the Shelf or an app in App Library and select
**Pin to Shelf**. Drag a pinned icon over another to save its new position.
Use **Move left**, **Move right** or **Unpin from Shelf** in the same menu.

Double-click a trusted standalone APK. Check its signer, then choose
**Install & open**. Reopening identical installed APKs skips installation.
Home → Device settings → Android apps → **Get F-Droid** downloads the
optional client from f-droid.org for review. On the first app installation,
Android may ask whether to allow F-Droid as a source. To proceed if you trust
it, choose Settings, allow that source, go back and confirm the app.

## Desktop controls

Move the pointer to the chosen third of the top edge. The edge stays clear
when idle. Turn off Auto-hide in Home → Productivity Bar to keep it open.
Adjust laptop brightness with the screen brightness keys, Control Center or
Home → Device settings → Power & battery. The slider needs a Linux backlight.

Android apps are experimental and off by default. In Home → Device settings
→ Android apps, enable the Vanilla Waydroid runtime with administrator approval.
Internet and 5 GiB free on /var are required. Only open APKs you trust.
Open a standalone x86-64 or universal APK in Files and confirm installation.
Android shares the host kernel. No Google services are included. Apps that
require them, ARM-only builds and split installers may be incompatible.
Disable Android on this device to stop its service without deleting app data.

## After the update

Sign in with the existing account and password. Check your files, Notes,
tasks, wallpaper and pinned applications. If you previously set up the
native desktop, its own pin list takes precedence over the old GNOME list.
Some GNOME extensions and preferences have no native equivalent.

Home has separate SaffronCore and Debian package update pages. Checking does
not authorize an install or restart. Keep using the signed Stable or Beta
channel you intend. Changing channels after installing 2.2 cannot
downgrade the desktop. Use a full pre-update backup to return to 2.1.

This release has been exercised in virtual machines. Check the release
verification record for limitations before using it on physical hardware.
