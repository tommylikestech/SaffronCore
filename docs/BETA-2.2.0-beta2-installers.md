# SaffronCore 2.2 Beta 2 · Double-click installers

This private Home package applies to an installed **2.2 Beta 2** desktop.
The earlier ISO, USB ZIP and public update feeds are unchanged. This is a
rebuild of the Home component at the same Beta 2 version. It does not require
reinstalling the OS, booting a USB stick or restarting.

## Apply it once

1. In Files, double-click `saffroncore-home_2.2.0~beta2_all.deb`.
2. Check that the installer lists **saffroncore-home**. Choose **Install package**
   and authenticate. You can close the window when it reports success.
3. If your previous file associations open an archive viewer, open Terminal in
   the folder containing this package and run the command below instead.

```sh
sudo dpkg -i ./saffroncore-home_2.2.0~beta2_all.deb
```

Existing personal file associations still take priority. If you previously chose
a different app, use **Open With** in Files to change it for that file type.

## Install an app

Double-click a local file in Files. The installer starts checking it immediately.

- **.deb** opens SaffronCore Package Installer and checks dependencies. Review
  the plan, click **Install package** and authenticate. Only install packages
  from trusted sources. A Debian package can run administrator scripts.
- **.apk** opens Android Apps. On first use, **Enable Android** requires
  administrator approval, internet access and 5 GiB free for Waydroid and
  Vanilla Android. After setup, the installer continues checking the same
  file. Review the filename and package ID, then click **Install APK**.
  Use standalone universal or x86-64 APKs. Android support is experimental.
  Google Play services and the Play Store are excluded.

The installer keeps a temporary private copy of the APK under your account.
Closing or cancelling the review discards the copy. The original file stays
in place. An existing Android app may be updated if it has the same package ID.
Check its version in Android settings after an update.

## Verification on 13 December 2026

Tested in the native SaffronCore session on QEMU after a 2.1 to Beta 2 upgrade.
The delivered Home package's SHA-256 is
`7790587579f3a799c3febab79c55fbabf13191d9e7f1d797b3ffa2f43170133c`.
Compared with the original Home package, only the installer associations
and Android installer code changed. The installed file hashes matched.

- Installed this Home package by double-clicking in Files. Verified both
  Debian MIME types and the Android MIME type with an empty user profile
  and in the upgraded account.
- Double-clicked a separate test .deb, checked that it waited for consent,
  authenticated and verified its installed file and package status.
- Double-clicked an APK, enabled Android, cancelled the APK review and checked
  cleanup. Opened it again, installed it and launched it from the App Library.
  Confirmed the running Android activity. The APK and .deb names included spaces.
- Checked invalid APK rejection, replacement of the original file during review,
  cleanup, Debian package and dependency checks, APT consistency, retained test
  data and recorded EFI and GRUB hashes. Secure Boot remained enabled.

These checks covered one virtual machine and test applications. They do not
establish compatibility with all hardware or third-party packages.
