# Applications in the native development session

The optional SaffronCore native session includes Flatpak alongside APT and
native `.deb` support. It does not depend on an application store. You can
install a store of your choice independently.

## Flatpak repositories and updates

Flathub is the default system repository. Inspect configured repositories with:

```sh
flatpak remotes --show-disabled
```

Install an application after reviewing its identity and requested permissions:

```sh
flatpak install flathub APPLICATION_ID
```

Flatpak applications and runtimes have their own update path:

```sh
flatpak update
```

SaffronCore system updates and Debian package updates remain in the existing
updater. They do not silently install Flatpak updates or restart the computer.

Flathub is optional. To disable it while keeping installed applications:

```sh
flatpak remote-modify --system --disable flathub
```

To remove the repository, first review and remove applications/runtimes using
it, then run:

```sh
flatpak remote-delete --system flathub
```

Flatpak asks for authorization when required. Do not bypass signature checking.
Explicit repository removal is remembered; replacing SaffronCore's default
metadata does not add it back. To restore it yourself:

```sh
flatpak remote-add --system --if-not-exists flathub /etc/flatpak/remotes.d/flathub.flatpakrepo
```

Other repositories can be added from their trusted `.flatpakrepo` descriptor,
for example `flatpak remote-add --user NAME /path/to/repository.flatpakrepo`.
Review the publisher, trust key and application licenses before installation.
Each application and runtime retains its own license and source obligations.

## Metadata provenance

The default is the official descriptor from
<https://dl.flathub.org/repo/flathub.flatpakrepo>, retrieved on December 8, 2026.
Its SHA256 is
`3371dd250e61d9e1633630073fefda153cd4426f72f4afa0c3373ae2e8fea03a`.
The primary public signing-key fingerprint is
`6E5C05D979C76DAF93C081354184DD4D907A7CAE`.
The descriptor contains repository configuration and a public verification key;
no private key, application binary or Flathub artwork is bundled. Flathub's name
identifies the repository and does not imply endorsement. Flatpak itself comes
from Debian with its copyright notice intact.

The descriptor is a Debian conffile at
`/etc/flatpak/remotes.d/flathub.flatpakrepo`. Normal dpkg conffile handling
preserves administrator edits or deletion during upgrades. No package install
script contacts Flathub, installs applications or resets existing repositories.

## Development limits

The existing GNOME fallback image still contains its original application
manager. The native session package does not require it; the future native
image's store-free package selection is a separate acceptance gate. Check
`VERIFICATION-2.2.0-native.md` for tested sandbox, portal and appearance paths.
This development guide does not certify all Flatpak applications or hardware.
