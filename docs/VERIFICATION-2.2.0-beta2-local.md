# SaffronCore 2.2 Beta 2 verification

13 December 2026 · Private x86-64 development build · `2.2.0~beta2`

These results cover the local files below. GitHub, the signed catalogs
and the public downloads remain unchanged. These local SHA-256 values identify
the tested copies. They do not authenticate a download from an unknown source.

| File | SHA-256 |
| --- | --- |
| SaffronCore-2.2.0-beta2-USB.zip | `2418772be8d48f0d4ccb91483af92f3004a8fd1532efa11865aa5f99f7aa1984` |
| saffroncore-recovery-update_2.2.0~beta2_all.deb | `f324922288b2c8102dc519b35eb38b92bf1d56726af61b8cb35ac67e32ce44c0` |
| SaffronCore-2.2.0-beta2-x86_64.iso | `b65ba9fdfe17b38d0e4b9c4b228b756983eea92b4d44ac5b48f8ae4511ed27b5` |

## Desktop and laptop controls

- Moved the pointer across the top of a 1280 × 800 desktop. Each selected
  third revealed the bar and leaving hid it. Checked the idle desktop, pinned
  mode, Super+B, Escape, notification menu and repeated App Library opens.
  Switched the Shelf alignment, search label, icon size and desktop cards.
  Restoring the preferences restored the prior layout.
- Clicked Previous, Pause, Next and Play in the running bar. A test MPRIS
  player received one previous, one next and two play/pause calls. The title
  and play button changed in the UI. Verified activity ownership and limits,
  notification actions and dismissal, and restoration of banner settings
  after Focus. These checks used the real session bus.
- A disposable QEMU guest booted with both ACPI test tables and a one-boot
  `acpi_backlight=video` option. Neither the test tables nor that boot option
  ships in the image. Clicking Control Center moved the kernel's
  `actual_brightness` from 10/20 to 16/20. Injected Linux brightness key
  events raised it to 17/20 and lowered it to 16/20.
  `tests/native-panel-backlight.py` then exercised the unprivileged Home and
  Control Center sliders and Shell actions through logind, checked both
  readouts against the kernel, and restored the original value. The battery
  fixture reported 55% with the icon present even when the percentage was off.
  The virtual desktop without a battery or backlight omitted those controls.
- Opened all 13 Home pages and 12 native device dialogs. Changed and restored
  text scaling, reduced motion, cursor blinking and the default JPEG handler.
  Exercised display scale preview and rollback, keyboard repeat settings,
  light/dark appearance and portal changes. Verified a virtual Ethernet
  disconnect/reconnect and tested audio volume, mute, channel balance, output switch
  and service recovery using the guest's NetworkManager and PipeWire.
  Opening a dialog alone does not validate every hardware operation.

## Installation and migration

- Checked versions, package file ownership, damage rejection, every ZIP entry
  and every inner checksum. Compared the archived package byte for byte with
  the tested recovery package and inspected the installer and guides inside
  the archive. The strict image audit covered 1,412 packages and 879
  configuration files. All upstream versions matched the supplied source
  mapping. The scan found no matching credential patterns. This is a bounded
  content check, not a security or license certification.
- Booted the final ISO using QEMU and OVMF Secure Boot. Verified the embedded
  checksums. Used Calamares on a blank 40 GiB virtual disk. The installer
  rejected three characters and accepted four. After reboot the greeter
  rejected a wrong password and accepted the correct one. The live session
  and installed system passed all 12 package identity checks, runtime file
  hash comparisons, native session checks and Flatpak checks. The installation
  preserved the recorded boot variables and unrelated EFI files. Secure Boot
  remained enabled. No failed system units were listed.
- Ran separate in-place upgrades from 2.1.0 and 2.2 Beta 1. For each, installed
  the local Debian recovery package, prepared, cancelled, prepared again and
  rebooted. Both offline transactions completed. Verified package state,
  unchanged recorded boot state, password login and data preservation. All
  five tracked files retained contents, ownership and modes. The checks also
  covered Notes and tasks, wallpaper, pinned apps, widget preferences, account
  and password state, and locally modified configuration.
- Checked removal of the retired GNOME desktop with the native package tests.
  Standalone applications, Keyring, shared libraries, settings schemas and
  some residual package configuration remain intentionally. The recovery
  archive retains transition support for older installations.
- Home's online check used the signed catalog despite a saved invalid mirror.
  It correctly offered no install or restart on the current build. Checked
  Stable/Beta channel selection and notifier behavior. Simulated update
  responses covered error states. No remote Beta 2 OTA was published or
  tested end to end.
- On a third, independent Beta 1 clone, extracted the exact ZIP above,
  ran `bash INSTALL-USB.sh` as administrator, and opened the installed Home.
  Checked for updates, prepared Beta 2, cancelled and confirmed the offline
  state was cancelled. Repeated the check and preparation. Chose **Restart &
  install** and authenticated. After the offline installation, logged in and
  confirmed Home reported Beta 2 installed. APT passed its consistency check.
  Secure Boot remained enabled and hashes of GRUB menu, EFI files and
  persistent boot variables were unchanged.

## Optional Android test

- Confirmed the default APK association with Android disabled and no Waydroid
  installed. Opened a locally built test APK via GIO. Approved setup in the
  polkit dialog and then confirmed APK installation separately. The setup used
  Debian Backports, Waydroid and the x86-64 Vanilla and MAINLINE images.
- Confirmed the test app's package path, generated desktop entry and running
  Android activity after launch. Checked 153 package IDs for Google Play
  services, Google Services Framework and Play Store. None of those three
  packages were present. No Google account or Google add-on package was used.
  The test covered one sample APK and the upstream image fetched that day.
- Disabled the managed runtime through the UI with administrator authentication.
  The container service stopped and was disabled. Test data and the downloaded
  images remained. The ISO contains no Android images.

## Limits and follow-up

- The Acer Aspire 14 AI's physical panel, hotkeys, firmware, Wi-Fi, Bluetooth,
  physical GPUs, external monitors, sleep and battery life need device tests.
  The VM results measure backlight requests and readback, not panel luminance.
  There is no performance comparison or battery-life claim. Dual-boot and
  encrypted installations were outside this run.
- The native settings inventory still omits some old GNOME features, including
  Night Light and a dedicated printer panel. External DDC/CI brightness is
  outside this build. Android apps requiring Google services or ARM-only
  libraries may fail. The APK result window had little lower clearance above
  the Shelf at 1280 × 800.
- The image build reported POSIX ACL attribute warnings during SquashFS
  generation. Some virtual GPU tests reported EGL fallback warnings. Fresh
  installation, session startup and the workflows above completed despite
  these warnings. No physical hardware or public-release certification is implied.
