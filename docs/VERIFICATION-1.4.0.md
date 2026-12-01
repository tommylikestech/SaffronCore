# SaffronCore 1.4.0 verification

This record distinguishes tests of the final release artifacts from earlier
development candidates. Release checksums and build provenance accompany
the downloads; Stable is a release designation, not hardware certification.

## Desktop and security checks

Tests used disposable QEMU/KVM guests on an AMD host, with 4 virtual CPUs,
6 GiB RAM, GNOME 48 and Debian 13. UEFI tests used OVMF with Secure Boot.
These are reference configurations, not physical Acer certification.

- Python and GNOME Shell JavaScript syntax checks pass. The existing signed
  update transport tests, search ranking tests and desktop layout tests pass.
- All nine Home pages open and retain their controls when revisited. Font
  chooser changes and restoration work. Active Focus ticking stops when
  another Home page is selected.
- Independent widget removal, taskbar sizing/alignment, compact Productivity
  Bar positioning, menu effects and Focus duration pass in the real shell.
- The bar retains its label actors across Focus ticks. Its reveal animation
  settles at full opacity; disabling animations makes repeated visibility
  changes immediate. Media pause/next/previous buttons reached a real MPRIS
  test service. Locking hides the session surfaces and prevents shell actions;
  Focus expires and restores notifications while locked.
- The local .deb handler opens the lightweight installer. A GUI installation
  succeeded after the real administrator-password prompt. Direct unprivileged
  execution, changed package bytes, a changed dependency plan, symlinks,
  non-regular files and a file unreadable by the requester were rejected.
- The firewall rejected an unsolicited TCP connection from a separate network
  namespace while outbound DNS/HTTPS worked. Reloading was repeatable.
  Disabling it retained an unrelated nftables table. First-boot selection
  preserved an existing firewall and a listening server. Normal Avahi
  discovery sockets no longer incorrectly suppress the default firewall.
- An actual 1.3.1 client fetched the signed 1.4.0 development candidate through
  an HTTPS text catalog, staged it, and completed the offline reboot. Tests
  preserved documents, pictures, editor settings, Notes/tasks, wallpaper,
  favorites, custom font, widget preference, account/password, file ownership
  and locally edited configuration. The offline phase retained the GRUB menu,
  every EFI file and persistent Boot-variable hashes. A replay was rejected.
- GRUB script validation accepts conventional existing Microsoft/Debian EFI
  entries and rejects unsafe directory names/UUIDs. File-preservation evidence
  detects changes to another OS or an existing fallback loader.
- All 41 SVGs in the restored icon theme match the 1.3.1 repository revision
  byte-for-byte; none embeds an image or references an external image. See
  [artwork review](ARTWORK-AND-ICONS.md) for provenance and review limits.

## Installation, updates and release content

- Fresh erase-disk BIOS and UEFI Secure Boot installations completed in the
  actual Calamares UI. The encrypted UEFI case used LUKS for root and swap;
  the disk passphrase and subsequently the account password worked. The live
  account/installer were removed, root stayed locked, automatic login stayed
  disabled, and the default firewall was active on first normal boot.
- Those two fresh-install cases used the preceding 1.4.0 candidate. The
  final image adds a persistent EFI loader identity and installer wording;
  application/security code is unchanged. The exact release ISO also passed
  legacy BIOS live boot and the graphical/services/extension smoke checks.
- A real 1.3.1 UEFI installation shared its existing 512 MiB FAT ESP with a
  second 1.4.0 root in 40 GiB of unallocated space. Calamares completed the
  manual alongside installation. Testing exposed a later shim-update loader
  collision; the final correction retains the identity in both main/default
  configuration and makes the branding fallback conditional, including the
  image build hook. The finished-image audit checks that hook output against
  the package. A fresh installation from the exact final ISO and Debian's
  real shim post-install script then passed with the
  original OS/account/document, first three partitions, every original EFI
  file and Boot variables unchanged. All 24 protected EFI files remained
  unchanged across shim maintenance. Both installed systems booted and
  accepted their account passwords; the new root retained Secure Boot and
  passed installed/desktop smoke checks.
- The installed updater's explicit firmware-restart action reached OVMF's
  firmware settings after the alongside installation and shim reconfiguration.
  This validates the reference UEFI implementation, not the physical Acer BIOS.
- A 1.3.0 BIOS installation completed a system-only update to the preceding
  1.4.0 candidate, retaining user data and boot state. A 1.3.1 UEFI Secure Boot
  installation completed the exact final 545,842-byte package through signed
  HTTPS catalog sequence 2026113022, Stable release sequence 2026113021.
  System-only preparation succeeded with an intentionally broken APT source,
  proving it does not refresh Debian indexes. That test source was removed
  before reboot. Password, personal files, settings, file ownership, edited
  configuration, GRUB menu, all EFI files and persistent boot-variable hashes
  were retained across preparation and the offline restart. Replay was rejected.
- The actual ISO's embedded checksums all passed. Its squashfs and package
  manifest match the audited image tree. All 1,630 installed packages are
  accounted for; all 1,628 upstream binary versions have corresponding source
  in the existing published archives. Both Intel and AMD early microcode are
  present, as are font/icon license notices.
- The image contains no extracted b43/b43legacy firmware, preconfigured user
  homes, populated machine IDs, NetworkManager credentials or SSH host private
  keys. Package auditing is clean. A pattern scan covered 1,094 configuration
  files with no credential findings. Source/package/ZIP scans had only two
  manually reviewed dummy example-domain URL fixtures, with no unresolved findings.
- Both USB and static-host ZIPs have exact file inventories and valid internal
  checksums. The recovery package embeds the exact released desktop package;
  the packaged source files match the repository. A final live-session APT
  metadata refresh and simulated upgrade found zero pending upgrades from
  the configured Debian, security and updates repositories.

## Home performance sample

Three runs of each version used the same installed guest and benchmark.
The timer measures Python imports plus widget construction, **not** first
displayed frame or whole-system boot time. Memory is measured after a short
settling period using `/proc/self/smaps_rollup`.

| Median | 1.3.1 | 1.4.0 development candidate |
| --- | ---: | ---: |
| Home construction, including imports | 3,764.49 ms | 288.30 ms |
| Home proportional memory (PSS) | 245.50 MiB | 120.65 MiB |
| Home resident memory (RSS) | 326.39 MiB | 201.20 MiB |
| Initially created pages | 8 | 1 |
| Initially created widgets | 1,228 | 204 |

This supports a substantially lighter Home startup in the test environment.
It does not mean the entire operating system uses half the RAM. The earlier
idle shell sample already measured zero CPU use over its short interval;
no idle-CPU improvement is claimed from that measurement.

## Final artifact identity and coverage limits

The final ISO is 2,135,228,416 bytes with SHA-256
`2e985c7f9015e25ae3ce94b8cdea27a63edf53cc729dfefd8c23512812397f38`.
The complete updater package is 545,842 bytes with SHA-256
`ee7e9b49a15f096b363d89dba109e14d1ffae962204dce414cec8bbf8817d2fe`.
Signed checksums, `iso-build.json`, image/media audits and the alongside
preservation report accompany the release. Anonymous public-download
verification is recorded separately after publication.

The image recipe was corrected after a documented firmware distribution
issue; [details and affected historical downloads](FIRMWARE-DISTRIBUTION.md).

Physical laptop suspend, Wi-Fi, fingerprint, battery behavior, firmware setup
access and all possible Windows/Linux dual-boot layouts cannot be certified
by these VM tests. No universal security, compatibility or legal guarantee
is implied by the Stable release designation.
