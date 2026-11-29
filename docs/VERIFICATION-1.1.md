# SaffronCore 1.1 verification record

November 22, 2026 (America/Chicago). This record covers SaffronCore's new desktop and the 1.1 generic x86-64 image. It does not establish physical laptop compatibility.

## Artifact

- Image: `out/1.1/saffroncore-1.1-generic-amd64.iso`
- Size: 2,126,544,896 bytes (about 2.13 GB / 1.98 GiB).
- SHA-256: `9754ea5d2125e73e2b1ffceed3b66f10f570b8e4573a1de9787667e86e2b976c`.
- The delivered copy matches the hash of the Linux build image used for boot tests.
- Debian 13; Linux `6.12.117+deb13-amd64`; GNOME Shell `48.7-0+deb13u2`; SaffronCore desktop `1.1.0`.
- Fresh live-build completed successfully. All 71 desktop defaults passed schema/type/range validation.
- Checksum, exact package manifest and build log are alongside the image. The original 1.0 image and record remain available.

## Final image checks

| Check | Result |
| --- | --- |
| BIOS live startup | Passed: desktop, dock and Home appeared automatically |
| UEFI Secure Boot live startup | Passed: desktop and Home; `mokutil` reports SecureBoot enabled |
| Live system checks in both firmware modes | Passed: services, zram, permissions, expected hardware packages, all four extensions, desktop launchers and diagnostics |
| Home-to-shell integration on the final image | Passed |
| Focus lifecycle tests on the final image | All five scenarios passed |
| Offline installation | Passed: Calamares completed on a blank 40 GiB UEFI/GPT disk with the virtual network adapter disconnected |
| Disk-only boot | Passed: ISO detached; installed disk reached the SaffronCore-branded GDM login |
| Installed Secure Boot | Enabled, with integrity lockdown and SaffronCore's installed Debian-signed shim |
| Installed-account policy and cleanup | Passed: chosen account has a password, root is locked, live account/passwordless sudo removed, installer/live packages removed |
| Installed filesystem and bootloader | Passed: ext4 root on `/dev/vda2`, EFI partition, SaffronCore firmware entry, disk swap and zram |
| Login and installed desktop | Passed: chosen password, active Wayland session, Home autostart, all four extensions and the complete system smoke checks |
| Installed Home-to-shell integration | Passed start/stop and notification restoration checks |
| Debian update access after installation | `apt-get update` succeeded against Trixie, Trixie updates and Trixie security HTTPS repositories |

## Desktop checks completed

Tested in the previously installed UEFI Secure Boot VM, upgraded locally to the 1.1 desktop package. QEMU/KVM on an AMD host, 4 vCPUs, 6 GiB memory, virtio software graphics and a disposable 40 GiB disk. No physical disk was partitioned.

| Check | Result |
| --- | --- |
| Compass exact-title ranking, accents, multiple words, metadata, no matches and result limits | Passed automated search tests |
| Super + K, arrow selection, Enter and Escape | Passed in the running shell |
| Search and launch an installed application | Calculator opened through Compass |
| Home launches Compass | Passed through the native Home button |
| Focus enabled-banner restoration | Passed |
| Focus preserves an existing disabled-banner preference | Passed |
| Focus expiration, early finish and explicit user notification changes | Passed |
| Extension disable/re-enable and Focus cleanup | Passed |
| Lock screen | Focus continued; Compass/Focus bus actions were ignored; timer expired and restored banners while locked; password unlock succeeded |
| Home's live countdown and Focus control | Passed; panel and Home share state |
| Home's Python-to-shell bus integration | Passed automated start/stop and banner-state assertions |
| Home page routing and single instance | `--page=appearance` and `--page=hardware` selected the existing window's page; one Home process remained |
| Scenes | Solstice and Daybreak wallpaper/app palette changes verified visually |
| Dock layouts | More open space set `dock-fixed` false; Signature dock restored true; switch state followed |
| Spaces | Menu showed window counts; switching to Space 02 changed the active workspace |
| Existing system smoke checks | Services, zram, permissions, driver packages, all four extensions and diagnostics passed |
| Hardware fallback unit tests | 3 passed |
| JavaScript, Python and shell syntax | Passed |

Development screenshots and test transcripts are in `out/1.1/qa/`. Final-image screenshots, installer transcript, network-disconnection evidence and test logs are stored separately in `out/1.1/qa/final/`.

## Limits

Physical Intel/AMD laptop performance, hardware video acceleration, Wi-Fi, Bluetooth, suspend, thermals, battery life, external displays, fingerprint readers and gaming performance remain unverified. No CPU-specific speedup is claimed. Encrypted installation, dual boot and manual partitioning need separate tests. The VM uses software rendering, so it cannot establish animation or blur performance on a laptop.

The 1.1 installation test used UEFI; BIOS was tested to the live desktop. The existing 1.0 record covers that release's BIOS and UEFI offline installations. A desktop package upgrade in this record is not an unattended operating-system upgrade mechanism. Manufacturer editions and the custom signed-manifest updater remain designs; Debian APT and Software provide updates.
