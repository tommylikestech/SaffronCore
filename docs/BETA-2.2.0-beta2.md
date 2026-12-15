# SaffronCore 2.2 Beta 2

This x86-64 prerelease for Intel and AMD PCs is on Testing. Stable remains
on 2.1.0. [Download Beta 2](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0-beta.2)
or read the [verification record](VERIFICATION-2.2.0-beta2.md).

**Restart or Shut Down** using the power icon at the right end of the Shelf,
or open Control Center with Super+S. Save your work and confirm. Escape or
Cancel leaves the computer running. A scheduled update runs on the next boot.

## Try it without reinstalling

Back up the system first. In Home → SaffronCore updates, choose Testing
(called Beta on newer builds), check for updates and choose **Download &
prepare**. Keep the charger connected. Choosing Stable later cannot roll back
the installed desktop.

For a local upgrade, extract the complete USB ZIP on a running SaffronCore
2.1.0 or 2.2 Beta 1 installation. From the extracted folder, run
`bash INSTALL-USB.sh`. In Home → SaffronCore updates, choose **Check for updates**
and **Prepare update**. Save your work before **Restart & install**. You can
cancel a prepared update before restarting. The local update needs no ISO boot.

The 2.1 upgrade replaces the GNOME session and GDM with SaffronCore and SDDM.
The Beta 1 upgrade also retires leftover Shell, Mutter, GDM and GNOME portal
packages. The migration checks APT's plan before scheduling a restart. It stops
on unexpected removals, held desktop packages and detected active or manually
installed GNOME Remote Desktop. It keeps edited configuration and user data.
The allowlist deliberately leaves shared libraries, Keyring and standalone
applications such as Files, Calculator and Calendar available. Some removed
packages may still appear with `rc` in dpkg because configuration files remain.

The native desktop runs on Wayfire. Switching to Stable after installation
cannot undo the migration. Use a full pre-upgrade backup for rollback.

## What to try

- Move the pointer to the selected third of the top edge. The idle dot is gone.
  Open Home → Productivity Bar to pick Left, Center or Right. Turn off Auto-hide
  to keep it open. Super+B opens it from the keyboard. Try media, notifications,
  Escape and Focus. The bar stays clear of fullscreen apps, Spaces and the App
  Library.
- Home → Device settings includes default applications and accessibility.
  Use Home → Widgets to move or remove the clock, calendar and Focus cards.
  Try left or centered Shelf icons and the Ask SaffronCore label in Taskbar.
  The App Library reuses one unfiltered grid between opens. App installation,
  monitor changes and appearance changes invalidate the cache.
- On a laptop, try the brightness keys, Control Center and Home → Device
  settings → Power & battery. The slider is shown for a usable Linux backlight.
  It selects the GPU interface before platform or firmware fallbacks. logind
  authorizes changes. There is no new device permission rule or firmware edit.
  External monitor DDC/CI controls and keyboard lighting are outside this test.
- Home → SaffronCore updates offers **Stable** and **Beta**. Beta maps to the
  existing signed testing feed. Checking saves that choice. Existing saved
  mirror URLs are ignored by Home and the sign-in notifier. Signed catalog and
  package checks remain in force. Debian package maintenance stays separate.

## Install an app from Files

The public Beta 2 ISO and update include both installers. Double-click a
downloaded `.deb` or `.apk` to start the appropriate installer. Check the
package identity and confirm before installing. A saved personal file
association takes priority over the desktop default.

## Android apps are experimental

The APK handler is included by default. Android stays off until an administrator
enables it in Home → Device settings → Android apps. Setup needs internet
access and at least 5 GiB free on the system volume. It adds the signed Debian
13 Backports source and installs Waydroid and the Android packaging tool.
Waydroid downloads its upstream LineageOS Vanilla and MAINLINE images for x86-64.
There is no Google services package, Play Store, Google account setup or bundled
APK store. No Android image or application is redistributed in this build.

Open an APK in Files or select **Choose APK**. Confirm the installation
separately. The APK runs through the signed-in user's Android session. Use
standalone x86-64 or universal APKs from sources you trust. Android containers
share the Linux kernel. They are not a safe way to analyze unknown software.
Apps requiring Google services, ARM-only native libraries or split installers
may fail. The installer checks for the launchable package and reports when it
cannot confirm one. It cannot verify a version change for an existing app.

Use **Stop my session** to stop Android for yourself or **Disable on this device**
to stop the managed service for all accounts. Disabling keeps packages,
the Debian source, downloaded images and user data. Independent Waydroid setups
are left in place. The desktop does not automatically update the Android image.
Manage runtime packages through Debian and use the upstream Vanilla image
upgrade procedure for Android itself.

QEMU installations use the software renderer for newly provisioned images.
Physical GPU compatibility and battery life require device testing.
See the [Waydroid installation guide](https://docs.waydro.id/usage/install-on-desktops),
[command reference](https://docs.waydro.id/usage/waydroid-command-line-options)
and [APK guide](https://docs.waydro.id/usage/install-and-run-android-applications).
