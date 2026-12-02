# SaffronCore 2.0.1 — urgent usability fixes

**Use 2.0.1 instead of 2.0.0.** Version 2.0.0's Settings integration was
incomplete: several essential device categories were difficult to reach.
This release corrects that gap and adds notification, update and identity
improvements. Existing 2.0.0 users can update in place without reinstalling.

## Complete device settings access

Home → **Device settings** has a searchable directory covering all 23 installed
GNOME panels, with 27 direct entries: Wi-Fi, Ethernet/VPN, Bluetooth, cellular,
sharing, remote desktop, displays, sound, power, mouse/touchpad, keyboard,
printers, color, tablets, accessibility, applications/default apps, notifications,
privacy, online accounts, search, wellbeing, users/passwords, language, date/time,
system details, multitasking and appearance.

Choose a row to open its complete native panel. **Open all device settings**
opens the full system Settings window. Advanced panels open separately and
retain their existing hardware services and permission checks. Home's
customization and two update pages remain integrated. Hardware-specific
options require supported devices; administrator changes require authentication.
Use Ctrl+F for Home categories or the device search field for specific controls.

## Notifications and update checks

The Productivity Bar has a **Notifications** row with a live count. Click it
to open the native calendar and notification history, scroll to older messages,
use their actions or clear them. Focus, Do Not Disturb and privacy remain intact.

After signing in, a delayed, unprivileged check reads the signed release text
file and simulates package upgrades using the latest downloaded package lists.
The existing APT daily timer refreshes those lists. The check never installs,
prepares, restarts or requests an administrator password. **Review updates**
opens Home; **Later** dismisses the notice. Offline failures do not create
repeated error popups. Disable it in Home → SaffronCore updates →
**Check for updates when I sign in**.

**Apps & system** describes updates for your SaffronCore device. A footer
explains the Debian foundation. Its Check button refreshes package lists before
offering installation; SaffronCore releases remain on their own page.

## Identity and polish

Fastfetch is included in the ISO and complete offline update. Its default
configuration displays the SaffronCore mark, name and actual version. Personal
Fastfetch configuration takes precedence. To view the shipped layout explicitly,
run `fastfetch --config /etc/xdg/fastfetch/config.jsonc`.

Original rounded sound, Wi-Fi and battery symbols distinguish their states.
A new SaffronCore cursor includes pointer, link, text, move, resize, grab, help
and animated busy states at 24, 32, 48 and 64 pixels; unprovided cursor names
fall back to Adwaita. Choose theme and size in Home → Appearance → **Pointer**.
Explicit user cursor choices are preserved.

## Update without reinstalling

1. Back up important files and connect power.
2. Open **Home → SaffronCore updates → Check for updates**.
3. When 2.0.1 appears, choose **Download & prepare**. This does not restart.
4. Save your work, then choose **Restart & install 2.0.1**.

For USB/local updating, extract every file from **SaffronCore-2.0.1-USB.zip**
and run `bash INSTALL-USB.sh`. Then open Home, check, prepare and restart when
ready. The complete bundle includes Fastfetch and its library and needs no
bootable USB or ISO boot. USB/local updating is recommended if OTA is unavailable.
On 1.x, begin in SaffronCore Updates; it opens Home after the desktop upgrade.

## Fresh installation and hardware

Verify **saffroncore-2.0.1-amd64.iso** against `ISO-SHA256SUMS`, then write it
to an 8 GB or larger USB. Writing the image erases that USB. Live login is
`saffroncore` / `live`. Installer thresholds remain a 64-bit Intel/AMD CPU,
3 GiB available RAM and 25 GiB available storage, not guaranteed performance
specifications. Existing users do not need the ISO.

Firmware and partitioning policy are unchanged. OTA does not flash firmware
or repartition disks. Read the [boot policy](BOOT-POLICY.md),
[verification and hardware limits](VERIFICATION-2.0.1.md) and
[risk notice](../RISK-NOTICE.txt). Keep backups; VM tests cannot certify every
physical device or dual-boot arrangement.
