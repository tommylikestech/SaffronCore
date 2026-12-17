# SaffronCore 2.2

SaffronCore is a Linux® distribution for 64-bit Intel and AMD PCs. It combines
Debian 13 with a Wayland desktop built around the SaffronCore Shelf, Spaces
and Productivity Bar. Home brings device settings, personalization and
updates together. APT, local Debian packages and Flatpak are available.

**[Get 2.2.0 Stable](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0)** · [Upgrade guide](docs/VERSION-2.2.0.md) · [Verification](docs/VERIFICATION-2.2.0.md) · [How it’s built](docs/HOW-ITS-BUILT.md) · [Source and licenses](docs/CORRESPONDING-SOURCE.md)

**The SaffronCore desktop is open source.** You can study, modify and
redistribute the original [desktop shell](packages/saffroncore-native-session/root/usr/share/saffroncore/native/shell.py),
[Home](packages/saffroncore-desktop/root/usr/share/saffroncore/welcome.py) and
other SaffronCore code under [GPL-3.0-or-later](LICENSE). The standard ISO
also includes non-free firmware, microcode and an Intel media driver.
See the [desktop source guide and hardware exceptions](docs/OPEN-SOURCE.md).

**Upgrading from 2.1 replaces GNOME® Shell and GDM with the native desktop
and SDDM.** Make a full, restorable backup first. Changing channels cannot
undo the migration. Use at your own risk. Read the [risk notice](RISK-NOTICE.txt).

## A note from the maintainer

SaffronCore 2.2 is the last feature update for a while. I need to focus on
school and make room for some things going on in my life. I’m taking an
extended break from operating system development. I hope to be back in
about a month, but please expect a month or two without new features.

I’m keeping the repository open and plan to provide security patches for
a limited time. I don’t have a firm return date or a guaranteed patch
schedule. Please keep installing Debian security updates through Home.
Thank you for using SaffronCore and for telling me what needed fixing.

## Getting started

- **Already installed** — In Home, open SaffronCore updates, select Stable and check for updates. Prepare 2.2.0, save your work and choose **Restart & install**. The same signed package reaches Beta users through Testing.
- **USB update** — If OTA is unreliable, extract the entire [USB kit](https://github.com/tommylikestech/SaffronCore/releases/download/v2.2.0/SaffronCore-2.2.0-USB.zip) and run `bash INSTALL-USB.sh` from that folder. Follow the steps in Home. You can do this from the running desktop.
- **New installation** — Verify the [ISO](https://github.com/tommylikestech/SaffronCore/releases/download/v2.2.0/SaffronCore-2.2.0-x86_64.iso) against the signed manifest before writing it to a spare USB drive. Review the selected disk and partition plan.

The installer checks for **3 GiB available RAM and 25 GiB storage**. Use
an 8 GB or larger USB drive for installation. These are installer thresholds.
We have no measured minimum for smooth everyday use. [Earlier VM benchmarks](docs/BENCHMARKS-2.2.0-beta1.md)
compare 2.1 with Beta 1. They do not measure the 2.2.0 Stable release.

## Using the desktop

Open Home with **Super+I**, search with **Super+K**, find apps with
**Super+A**, switch Spaces with **Super+E**, and open Control Center with
**Super+S**. Press **Super+B** for the Productivity Bar or **Super+L** to lock.
Right-click an app to pin it and drag Shelf icons to reorder them.

Fresh installs use Thunar and a new set of desktop tools. Upgrades retain
standalone applications until you [review the optional switch](docs/VERSION-2.2.0.md#switch-desktop-apps).
The desktop keeps Keyring and shared libraries for saved credentials and
application support. File Check, Vault and experimental Android app support
are opt-in. [Desktop guide](docs/SIGNATURE-DESKTOP.md) · [Security](docs/SECURITY.md)

## Building and maintaining SaffronCore

Read the [native build guide](docs/NATIVE-TESTING.md), [boot policy](docs/BOOT-POLICY.md)
and [release checks](docs/PUBLIC-RELEASE.md#release-acceptance). The native
profile installs twelve SaffronCore packages. The legacy GNOME adapter is
built separately and excluded from the native image. The [2.1 release](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.1.0) remains available for reference.

SaffronCore is independent of the Debian Project and the GNOME Foundation.
Neither project sponsors or endorses this distribution. Debian is a registered
trademark of Software in the Public Interest, Inc. GNOME® is a registered
trademark of the GNOME Foundation. Linux® is the registered trademark of
Linus Torvalds in the U.S. and other countries.
