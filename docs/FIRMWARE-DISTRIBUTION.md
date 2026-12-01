# Firmware distribution review

SaffronCore 1.4.0 uses an explicit list of Debian-packaged redistributable
firmware. Automatic live-build firmware inclusion is disabled because it
also selected the contrib packages `firmware-b43-installer` and
`firmware-b43legacy-installer`. Their maintainer scripts download Broadcom
driver archives and extract firmware outside Debian's binary packages.

The [Debian b43 documentation](https://wiki.debian.org/bcm43xx) states that
this firmware is excluded from Debian because of its license. The
[Fedora firmware guidance](https://fedoraproject.org/wiki/Firmware) also
identifies b43/b43legacy firmware as lacking a redistributable license.
This is a specific documented distribution issue, separate from the
desktop icon review.

The public image build rejects those installers and extracted firmware
directories. It retains the kernel's open-source b43 drivers and Debian's
redistributable `firmware-brcm80211` for supported Broadcom devices. Older
b43/b43legacy adapters may need a separately obtained firmware installation
after installing the operating system; a wired or other supported connection
may be needed. This does not affect Intel or AMD CPU support.

Two optional legacy device packages, `firmware-ipw2x00` and `firmware-ivtv`,
also remain available through Debian APT instead of being preinstalled.
Their packaged license dialogs require the recipient's agreement; the
automatic image build does not supply that agreement on behalf of users.
These cover older Intel Pro Wireless 2100/2200/2915 adapters and particular
TV-capture devices, respectively. Modern Intel Wi-Fi uses the separately
included `firmware-iwlwifi` package. This is an acceptance-condition issue,
not a claim that all redistribution of those two packages is forbidden.

The explicit list also retains the previously included Atmel, BlueZ and
DAHDI firmware, INDI device support and the free `b43-fwcutter` utility.
Their Debian-packaged notices allow the distributed forms subject to their
stated conditions; the notices and unmodified files remain together.
The extraction utility does not itself supply Broadcom firmware. Software
is not excluded merely because someone else owns its copyright.

An OTA desktop update does not remove existing users' locally installed
firmware or working Wi-Fi configuration. The correction concerns firmware
distributed inside the downloadable installation image. Package copyright
notices and corresponding-source records remain available with the release.
