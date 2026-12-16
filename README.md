# SaffronCore — a Linux distribution

SaffronCore is a Debian-based Linux distribution for x86-64 Intel and AMD PCs.
It combines the Debian 13 foundation with its own desktop packages, Home,
Productivity Bar, Shelf, Spaces, App Library, Notes and signed system updater.
APT, native .deb applications and the freedom to choose your applications remain
part of the operating system.

## 2.2 Beta 4 on Testing

**[2.2 Beta 4 is available on Testing](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0-beta.4).**
Double-click a trusted Android APK, review it and choose **Install & open**.
Open the same file again to launch the installed copy. **Get F-Droid** is an
optional download in Android Apps. Right-click an app in App Library or on
the Shelf to pin it, then drag the icon to change its position.

[Download the beta](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0-beta.4) · [Upgrade guide](docs/BETA-2.2.0-beta4.md) · [Test results](docs/VERIFICATION-2.2.0-beta4.md) · [2.1.0 Stable](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.1.0)

**Restart or Shut Down** from the power icon at the right end of the Shelf
or press **Super+S** for Control Center. Both ask for confirmation. Beta 2
also adds laptop brightness controls, an edge-revealed Productivity Bar and
double-click installers for .deb files and standalone APKs. Optional Android
support uses Waydroid with Vanilla Android and no Google Play services.

**Upgrading from 2.1 removes GNOME Shell, Settings, Software and GDM.**
SaffronCore now runs its own Wayland desktop on Wayfire, with its own SDDM
sign-in theme. This is a testing release for a spare machine or virtual machine.
Use a full restorable backup. Returning to the Stable channel will not undo a
desktop migration. Stay on 2.1.0 Stable if you want to keep GNOME.

On 2.1.0 or Beta 1, open Home → SaffronCore updates. Choose Testing, check, download
and prepare. Save your work before selecting Restart & install. To cancel before
the restart, use Home or run `sudo saffroncore-system-update --cancel`.
For unreliable OTA connections, use the complete USB archive and its
`START-HERE.txt` on your running system. A clean installation uses the ISO.

See the [architecture audit](docs/NATIVE-2.2-AUDIT.md),
[original plan](docs/NATIVE-2.2-PLAN.md) and
[development history](docs/VERIFICATION-2.2.0-native.md).

## Native desktop features

- Separate SaffronCore Native login session using Debian's Wayfire compositor.
- Original artwork and icons, Shelf, paged App Library, own Spaces and existing
  Home/Notes/Ask.
- Own Control Center using NetworkManager, UPower, PipeWire and power profiles.
- Native network, Bluetooth, displays, sound, power, keyboard, pointer and clock
  controls and native account management inside Home. Advanced settings and
  accessibility still need further acceptance.
- Compact Productivity Bar with MPRIS controls, artwork, app activities, Focus
  and on-demand notification history with active-message actions.
- Horizontal finger-tracked workspace gestures, keyboard alternatives and reduced
  motion. No GNOME vertical overview in the native session.
- Original branded lock screen with a glass clock, personal greeting, Home
  customization and established PAM authentication; polkit and desktop portals.
- Existing signed HTTPS text-feed updater and Debian package management retained.

This is a working GNOME-free development desktop, with remaining limitations. Read the
verification record before testing. Device settings, Productivity Bar feature
parity, appearance consistency and physical hardware acceptance remain in progress.

## Build and test the native desktop

Use the [native development guide](docs/NATIVE-TESTING.md) for the complete
package set, image recipe and explicit migration sequence. The native profile
now requires the SaffronCore login theme and recovery helper. It consists of
twelve packages; the thirteenth built package is the optional GNOME adapter.
Do not install a wildcard containing that adapter on a native-only system.

Build in a dedicated Debian 13 amd64 environment and use a fresh output
directory. The lock module and login helper have pinned upstream dependencies;
their build recipes and the verification record describe the tested boundary.
Keep frozen package bytes unchanged. Building does not sign, publish or change
update feeds.

On the native desktop, **Super+A** opens Your apps, **Super+E** opens Spaces,
**Super+K** opens Ask, **Super+I** opens Home and **Super+L** locks the session.
**Ctrl+Super+Left/Right** switches workspaces; adding **Shift** moves the active
window. **Escape** or clicking outside dismisses Spaces and Your apps. The Shelf
also provides application, workspace and Control Center buttons.

The complete updater carries the native packages and 64 pinned Debian
prerequisites. It tests the installation and removal plans before scheduling
a restart. During the offline restart it configures and verifies the native
packages, selects SDDM, then removes a specific list of GNOME desktop components.
It keeps independent applications, GNOME Keyring, GTK and hardware services.
If an extra application would need removal, preparation stops.

## Boot and security

Secure Boot uses Debian's signed shim/GRUB/kernel chain and remains supported.
The native desktop package does not flash firmware, modify EFI files, change
boot priority, alter passwords or install updates automatically. VM verification
does not certify physical Acer firmware or all dual-boot configurations.
See [boot policy](docs/BOOT-POLICY.md), [security](docs/SECURITY.md),
[third-party notices](docs/THIRD-PARTY.md) and
[corresponding source](docs/CORRESPONDING-SOURCE.md).

For the main Stable release, use the [2.1 guide](docs/VERSION-2.1.0.md)
and its [historical verification](docs/VERIFICATION-2.1.0.md). The existing minimum
installer thresholds are x86-64 Intel/AMD, 3 GiB available RAM, 25 GiB storage and
an 8 GB installation USB. Native 2.2 performance minimums are not established.
