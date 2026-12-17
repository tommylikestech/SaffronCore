# Beta 4 desktop repair verification

Local build, 16 December 2026. This work uses the existing
`2.2.0~beta4` component versions for a coordinated local reinstall. It
does not update the release feed, recovery package on the laptop or ISO.

## Changes and results

* Tested on a disposable x86-64 QEMU installation upgraded from 2.1
  to the published native Beta 4. Verified password login after a restart,
  Secure Boot enabled, NetworkManager and SDDM running, clean dpkg audit and
  APT dependency checks. No firmware operations were added.
* Reproduced a silent APK activation when launching from a short-lived
  process. Direct double-click already worked on the original VM in some
  contexts. The cause on the physical Acer is unconfirmed. The new D-Bus
  launcher displayed the APK installer from a short-lived launcher, the
  file manager and the desktop portal. Enabled Vanilla Android in the VM,
  installed the F-Droid APK and verified the foreground activity. A repeat
  double-click in Thunar launched the installed app. A Debian package opened
  the SaffronCore package installer and showed the approval requirement.
* With opt-in File Check and real local ClamAV definitions, the standard
  harmless EICAR test file and an archive containing it were flagged.
  A clean companion was released. Cancel preserved the isolated item and
  confirmed deletion removed only the intended held copy. A clean sparse
  file at 1 GiB returned, a file one byte larger stayed held, and Scan now
  recovered a 114 MiB item held under the old limit. The service hit its
  2 GiB memory ceiling including cache during large-file testing. No OOM
  kills were observed. A slow or complex input can still time out and stay
  pending review. See the [EICAR test file](https://www.eicar.org/download-anti-malware-testfile/).
* Clicked a current warning and a history card in the Productivity Bar.
  Both opened Security. Turning off monitoring left Home open. The first
  history implementation left the bar expanded. Repeated after correcting
  it and verified that the bar closed.
* Created, opened and locked Vault through Home. After reboot and switching
  file managers, launched Vault from App Library, unlocked in Thunar,
  verified the original content and locked again. Another unprivileged
  account could not read either view. Tested busy locks, incorrect
  passphrase, copied store, damaged block, missing configuration, symlink
  and occupied mount targets, and original Beta 4 key compatibility.
  The source data survived. The higher scrypt cost applies to newly
  created stores. No existing encrypted key was rewritten.
* Exercised the native Monitor button in Home, process search and confirmed
  termination of a test sleep process. Opened Clock in App Library, checked
  calendar and Date & time navigation, and received a timer notification.
  Monitor and Clock are new SaffronCore tools. Other replacements are
  independent Debian applications. A launcher run under a deliberately
  short-lived systemd test unit can terminate ordinary non-D-Bus children.
  Tested the real desktop launch paths separately.
* Verified 92 compiled cursor names at 16 resolutions. Changed the shared
  size between 24, 48 and 32 px and checked Wayfire, activation environment
  and XWayland. Thunar, Ristretto and qpdfview inherited 32 px. Restored
  24 px. Client-drawn cursors and mixed-DPI physical monitors remain unverified.

## Migration

The opt-in switch removed 31 listed packages in the upgraded VM. No
additional package removals were allowed. Tested restoring the 31 through
APT and reinstalling the three archived originals. Repeated the repair
and switch with a data baseline. All five test files, ownership, permissions,
Notes and Tasks, account and password record, wallpaper, widget and font
preferences, local configuration and encrypted store checksums survived.
The missing Nautilus pin mapped to Thunar at the same position. An initial
QA invocation passed a fixture label as the version and failed that assertion.
Rechecked the same baseline with the installed version and all assertions passed.

No visible `org.gnome.*` launcher remained on the default fixture.
GNOME Shell, GNOME Control Center and the GNOME session were absent.
Shared libraries, settings schemas, account services and the PAM-integrated
keyring remain. Do not wildcard-purge GNOME packages. The switch does not
convert calendars, contacts, saved alarms or other private app formats.
It leaves user data and explicit personal associations in place. Some
optional legacy utilities have no direct equivalent.

## Scope

The final rebuild changed the image MIME defaults. Compared extracted
payloads with the prior test build, reinstalled all three final packages,
reran the data and installed regression checks and opened an image from
Thunar. Verified file associations for APK, DEB, ZIP, PDF, text and folders.
The native and legacy image-profile tests and component packaging checks
passed. The earlier APK regression test timeout was fixed by driving a
real GLib main loop. The desktop validator gave an optional category hint
for Vault. The VM used software graphics.

This is local repair evidence only. No new ISO, fresh installation,
signed OTA, publication or physical laptop validation was performed.
The checker runs after saving and cannot detect every threat. These
tests do not establish resistance to every method of extraction. Apps in
the same account can read an unlocked vault. External plaintext copies,
metadata, caches, root access and a compromised host remain concerns.
See the [gocryptfs threat model](https://nuetzlich.net/gocryptfs/threat_model/).
