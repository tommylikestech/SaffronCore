# SaffronCore 2.0.0

SaffronCore 2 makes the desktop a set of maintained SaffronCore components,
with Debian 13 and GNOME 48 providing the underlying system. The familiar
shelf, original icons, wallpapers, widgets, app library and Productivity Bar
remain, along with your existing customization.

## Desktop and device controls

**Home** is the main Settings app. The former Settings launcher opens Home,
and the duplicate default Settings pin is merged into it once. Native advanced
hardware panels remain available from Device & input. Home is the control hub. It has a new overview, a live thumbnail of your
wallpaper and pinned apps, grouped navigation and local settings search.
Press **Ctrl F** to find a setting. Navigation folds away on compact windows.
Pages load when opened; the wallpaper preview uses a bounded background
thumbnail instead of loading a full-resolution image into the small preview.

Device & input includes touchpad preferences and Night Light, with direct
access to the system's network, Bluetooth, display, sound and accessibility
panels. Notifications & lock brings notification privacy, sounds, idle timing
and locking into Home. About this device contains hardware information and
available power profiles. Two update pages live inside the same Home window:
**SaffronCore updates** for desktop releases, and **Apps & system** for Debian
security fixes, drivers, apps and libraries. Original update artwork, clear
status cards and activity indicators distinguish the two paths. Package lists
load 50 rows at a time; Show more reveals the rest.

The **control center** has a SaffronCore layout, coordinated surfaces, direct
Focus and desktop-widget controls, and shortcuts for Appearance, Devices and
Updates. The settings button opens SaffronCore Home. Hardware controls retain
their native services, submenus and permission checks. Accent colors follow
your existing preference.

## Spaces and your apps

Press **Super** or swipe up with three fingers to see Spaces: live windows,
workspace previews, search and one SaffronCore shelf. Swipe down to return.
A second upward swipe stays in Spaces instead of entering a second app grid.
Use **Your apps** or **Super A** to open SaffronCore's app library, with its
horizontal paging gestures. Tap outside or press Escape to dismiss it.
Native window selection, drag-to-workspace and keyboard search remain.

Home, Ask, Notes, Updates and the package installer share application-scoped
control styling. They respect interface fonts and light/dark preferences.
Desktop clock cards now follow the system clock event instead of polling at
an arbitrary 30-second interval.

## Branded authentication

The SaffronCore logo appears on the sign-in password page and native Shell
authentication prompts. The requested action, account name, password entry,
error messages and Cancel button remain in the native authentication flow.
The branding code does not read passwords or change PAM/Polkit decisions.
Third-party applications can have their own dialogs.

## Update an existing installation

Back up important files, then open **Home → SaffronCore updates → Check for
updates → Download & prepare → Restart & install**. On 1.x, begin in the
existing System Update app. The new updater keeps a standalone window until
Home has been upgraded, then its shortcut opens the integrated page. Checking alone
does not install or restart. System package maintenance remains a separate
checked action.

The updater reads the signed HTTPS `releases.txt` and direct package files;
it does not use GitHub's API. Hosting limits still apply.

**USB/local update is recommended if OTA is unavailable.** Download the complete
`SaffronCore-2.0.0-USB.zip`, extract every file and run `bash INSTALL-USB.sh`.
Open SaffronCore Updates, check, prepare the update and choose when to restart. The USB does not need
to be bootable, and no disk formatting or ISO boot is required for this update.

The bundle contains Core, Shell, Home, Notes and the desktop integration
package. Each package is verified before preparation and again before offline
installation. All versions are aligned; use the complete update rather than
installing an individual component alone. [Package architecture](PACKAGES.md).

Personal files, Notes/tasks, accounts and customization stay in their existing
locations. The old Settings favorite is merged into Home; unrelated pins keep
their order. You can still unpin Home afterward. This is an in-place Debian package update, not an atomic filesystem
rollback. [Recovery instructions](recovery/START-HERE.txt).

## Fresh installation and hardware

Download `saffroncore-2.0.0-amd64.iso`, verify `ISO-SHA256SUMS`, and write it to
an 8 GB or larger USB. Writing the image erases that USB. The live account is
`saffroncore` with password `live`; choose your own password when installing.

Installer thresholds remain a 64-bit Intel/AMD CPU, **3 GiB available RAM** and
**25 GiB available storage**. They are installation thresholds, not a certified
minimum for smooth everyday use. Reference VMs use four CPU cores and 6 GiB RAM.

The bootloader, partitioning and firmware policies remain those of 1.4.1.
SaffronCore does not flash firmware or rearrange UEFI BootOrder. Existing EFI
loaders are preserved. Review the installer disk plan carefully: erase-disk
installation destroys the selected disk's contents. For another OS, use
unallocated space or a reviewed manual layout, preserving the existing EFI
partition without formatting it. [Boot policy](BOOT-POLICY.md).

See [verification](VERIFICATION-2.0.0.md) for measured checks and remaining
hardware limits. Physical Acer firmware, Wi-Fi, suspend, fingerprint hardware
and every dual-boot layout are not certified by VM tests. Use at your own risk
and with backups; [risk notice](../RISK-NOTICE.txt).
