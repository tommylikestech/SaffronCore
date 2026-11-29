# SaffronCore 1.0 verification record

Built and tested locally on November 20, 2026 (America/Chicago). This record describes the delivered generic x86-64 image. Physical laptop testing is still required.

## Artifact

- File: `out/saffroncore-1.0-generic-amd64.iso`
- Size: 2,126,544,896 bytes (about 2.13 GB / 1.98 GiB)
- SHA-256: `82b6b5ba1aec4a14be200c7b4e06dc7a2a334dcea2051e331c7fbe72d4346f96`
- The image copied into `out/` matches the hash of the image booted in the final VM tests.
- Debian 13 Trixie; Linux `6.12.117+deb13-amd64`; GNOME Shell `48.7-0+deb13u2`; Calamares `3.3.14-1`; SaffronCore desktop package `1.0.0`.
- Full versions and build transcript: `out/package-manifest.tsv` and `out/build.log`.

## Test environment

QEMU with KVM under Ubuntu 24.04 WSL2 on an AMD Ryzen AI 9 HX 370 host. Each disposable VM used 4 virtual CPUs, 6 GiB RAM, a 40 GiB virtual disk, virtio graphics with software rendering, and a virtual network adapter. Tests used SeaBIOS and OVMF; the Secure Boot VM used enrolled Microsoft keys and signed Debian shim/GRUB/kernel components. No physical disk was partitioned.

## Completed checks

| Check | Result |
| --- | --- |
| Fresh live-build image and Debian package build | Passed |
| Python hardware tests: Intel/AMD identification, unknown vendor, missing command | 3 tests passed |
| GSettings schema, key, variant and enum validation | 71 defaults passed against the shipped GNOME/extension schemas |
| Shell script static checks and Python compilation | Passed |
| BIOS live boot to graphical desktop | Passed; automatic login and SaffronCore welcome |
| UEFI live boot with Secure Boot | Passed; `mokutil` reports enabled and kernel lockdown reports integrity mode |
| System identity, GDM graphical target, NetworkManager and power service | Passed in both final live VMs |
| Compressed RAM swap and expected Intel/AMD driver packages | Passed in both final live VMs |
| SaffronCore, Dash to Dock, Blur my Shell and AppIndicator extensions | All four active in both final live VMs |
| Desktop launcher validation and package file permissions | Passed |
| Offline installation to a blank 40 GiB disk, BIOS/MBR | Passed with the network adapter disconnected |
| Offline installation to a blank 40 GiB disk, UEFI/GPT | Passed with the network adapter disconnected |
| Disk-only boot with the ISO detached, BIOS and UEFI | Both reached GDM automatically; SaffronCore boot artwork and login logo verified |
| Secure Boot after installation | Enabled; integrity lockdown active; firmware entry uses SaffronCore's installed Debian-signed shim |
| Installed account policy and live-session cleanup | Both passed: chosen account has a password, root is locked, no live account or passwordless sudo remains, installer removed |
| Installed root filesystem, swap and bootloader | Both passed: ext4 disk root, zram plus disk swap, correct BIOS or EFI bootloader |
| Login to the installed desktop | Both passed with the chosen password; active Wayland sessions confirmed |
| Installed desktop integration | Both passed the same service, zram, extension, launcher and diagnostics checks as the live image |
| Debian update access after installation | `apt-get update` succeeded on both; Trixie, Trixie updates and Trixie security HTTPS repositories reachable |
| Appearance and supported power-profile controls | Glass toggle and Quiet profile were exercised in the preflight VM using the same application implementation |
| Dock visibility control on the final installed image | Passed; the desktop screenshot shows the dock kept visible through the Appearance switch |

Screenshots, installer transcripts, network-disconnection evidence and test output are retained in `out/qa/final/`. Earlier development runs are separate from this final evidence.

## Limits

The VM cannot establish physical Intel or AMD laptop compatibility, hardware video acceleration, Wi-Fi/Bluetooth support, suspend/resume, battery life, fingerprint support, fan behavior, external displays or gaming performance. No CPU-specific speedup is claimed. The Intel-only thermal service deliberately skips virtual machines.

Encrypted installs, dual boot, manual partitioning, boot recovery after lost UEFI variables, and upgrades from earlier SaffronCore versions have not been verified. Secure Boot success in OVMF does not guarantee every laptop's firmware/key configuration. Follow [the laptop checklist](LAPTOP-TEST.md) before moving personal data.

The ISO is a personal first release. The custom updater and vendor editions are blueprints only; Debian package/security updates are the available update mechanism.
