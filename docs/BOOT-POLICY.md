# Boot policy

No Acer BIOS firmware is supplied or flashed. The observed laptop symptom is not proof that firmware was corrupted. Physical diagnosis requires its exact model, firmware revision and boot behavior.

## Secure Boot and the native 2.2 prototype

Secure Boot support uses Debian's signed shim, GRUB and distribution kernel.
The optional native desktop runs in userspace and does not require Secure Boot
to be disabled, custom firmware, a replacement key or a custom kernel module.
It does not turn Secure Boot on inside firmware: the owner controls that setting.
Third-party unsigned kernel modules need their own appropriate signing process.

The 4 December 2026 native-session VM tests reported `SecureBoot enabled` and
kernel integrity lockdown. Installing the native package preserved hashes of
every EFI file and `Boot*` variable. A separate boot with fresh Microsoft-key
OVMF variables reached the native desktop with Secure Boot still enabled.
These checks cover the disposable VM and tested package, not all Acer firmware,
dual-boot configurations or future release artifacts. See the native verification
record for failures, the test environment and remaining acceptance work.

## Installation and update policy

The preview installer used Calamares' default bootloader module, which could create firmware boot entries and replace an existing fallback loader. Version One replaces that module with `saffroncore-bootloader`.

On UEFI, the job checks the mounted target and EFI System Partition, backs up an existing SaffronCore loader, disables future GRUB NVRAM/removable-path updates in Debian's debconf, and runs signed GRUB installation with `--no-nvram`. It hashes Boot variables before and after and stops on an unexpected change. Evidence is stored under `/var/lib/saffroncore/boot-install` on the installed system.

An empty fallback directory receives signed shim as `BOOTX64.EFI`, signed GRUB, MokManager if available, and the GRUB locator configuration. SaffronCore does not deploy shim's fallback registration executable. An existing fallback directory is preserved. This trades automatic boot priority for preserving another installation's boot path: select `EFI/SaffronCore/shimx64.efi` in an existing boot manager when necessary.

In 1.4.0, an existing SaffronCore loader belonging to another root filesystem
is preserved as well. The new installation uses
`EFI/SaffronCore-<new-root-filesystem-UUID>/shimx64.efi`; its precise path is
recorded in the installation evidence directory. The job checks FAT type and
free space before installing and compares hashes of unrelated EFI files
afterward. The partition UI permits reuse of a smaller existing ESP, with a
64 MiB minimum and 512 MiB recommended size; the loader requires 16 MiB free.
Reuse an existing shared ESP **without formatting it** and review the
installer's partition summary before proceeding.

The selected loader identity is retained in `/etc/default/grub` and
`/etc/default/grub.d/zz-saffroncore-loader.cfg`. Debian's shim maintainer
script and `grub-install` must resolve the same `GRUB_DISTRIBUTOR` regardless
of configuration-fragment order. The packaged branding default only supplies
an identity when one is unset. Keeping this identity prevents a later shim update from selecting
the first SaffronCore installation's directory on a shared ESP. A second
installation's GRUB titles can include its UUID to distinguish it.

The UEFI menu can chain existing Microsoft, Debian and other conventional
EFI loaders found on the selected ESP. It validates names before generating
GRUB entries and does not mount or execute the other OS to build that list.
Loaders on a different ESP or with an unusual filename may need an entry in
the existing boot manager. Firmware setup/file-picker access is still needed
on systems whose existing boot manager cannot select a newly installed OS;
preserving boot order cannot guarantee automatic selection of SaffronCore.

Legacy BIOS installation writes GRUB to the disk selected in the installer's reviewed partition plan. It does not flash motherboard firmware. The signature desktop update leaves the existing GRUB menu unchanged and does not run `update-grub`, `grub-install`, `efibootmgr`, or a firmware flasher. Rebuilding an existing menu was removed because a changed os-prober policy could otherwise omit another OS's entries.

For an explicit fresh BIOS installation, Debian's `os-prober` is enabled to
discover other installed systems. This is distinct from a desktop OTA update,
which retains the existing menu. Partition choices and other operating
systems' disk encryption can limit automatic discovery.

The combined online update also runs Debian APT maintenance. Debian package scripts can update kernels and bootloader files. Before that maintenance, SaffronCore reasserts `grub2/update_nvram=false` and `grub2/force_efi_extra_removable=false`, preserving the configured no-NVRAM/no-forced-fallback policy. Package holds are respected and removals are refused. The package-update VM tests retained every EFI file and Boot-variable hash, but did not force a new GRUB/kernel version. Physical firmware behavior and future package scripts cannot be guaranteed by those tests.

The explicit firmware-settings button requests `systemctl reboot --firmware-setup`. This uses the UEFI setup request when supported, so it is a deliberate firmware-variable request by the user, separate from installation/update. No promise is made that broken or unsupported firmware will honor it.

Debian documents [`grub-install --no-nvram`](https://manpages.debian.org/trixie/grub2-common/grub-install.8.en.html). This reduces a specific class of boot-entry changes; it is not a guarantee against hardware faults, power loss, disk errors or unrelated firmware behavior. Backups and physical laptop testing remain necessary.
