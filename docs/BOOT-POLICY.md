# Boot policy

No Acer BIOS firmware is supplied or flashed. The observed laptop symptom is not proof that firmware was corrupted. Physical diagnosis requires its exact model, firmware revision and boot behavior.

The preview installer used Calamares' default bootloader module, which could create firmware boot entries and replace an existing fallback loader. Version One replaces that module with `saffroncore-bootloader`.

On UEFI, the job checks the mounted target and EFI System Partition, backs up an existing SaffronCore loader, disables future GRUB NVRAM/removable-path updates in Debian's debconf, and runs signed GRUB installation with `--no-nvram`. It hashes Boot variables before and after and stops on an unexpected change. Evidence is stored under `/var/lib/saffroncore/boot-install` on the installed system.

An empty fallback directory receives signed shim as `BOOTX64.EFI`, signed GRUB, MokManager if available, and the GRUB locator configuration. SaffronCore does not deploy shim's fallback registration executable. An existing fallback directory is preserved. This trades automatic boot priority for preserving another installation's boot path: select `EFI/SaffronCore/shimx64.efi` in an existing boot manager when necessary.

Legacy BIOS installation writes GRUB to the disk selected in the installer's reviewed partition plan. It does not flash motherboard firmware. The signature desktop update leaves the existing GRUB menu unchanged and does not run `update-grub`, `grub-install`, `efibootmgr`, or a firmware flasher. Rebuilding an existing menu was removed because a changed os-prober policy could otherwise omit another OS's entries.

The combined online update also runs Debian APT maintenance. Debian package scripts can update kernels and bootloader files. Before that maintenance, SaffronCore reasserts `grub2/update_nvram=false` and `grub2/force_efi_extra_removable=false`, preserving the configured no-NVRAM/no-forced-fallback policy. Package holds are respected and removals are refused. The package-update VM tests retained every EFI file and Boot-variable hash, but did not force a new GRUB/kernel version. Physical firmware behavior and future package scripts cannot be guaranteed by those tests.

The explicit firmware-settings button requests `systemctl reboot --firmware-setup`. This uses the UEFI setup request when supported, so it is a deliberate firmware-variable request by the user, separate from installation/update. No promise is made that broken or unsupported firmware will honor it.

Debian documents [`grub-install --no-nvram`](https://manpages.debian.org/trixie/grub2-common/grub-install.8.en.html). This reduces a specific class of boot-entry changes; it is not a guarantee against hardware faults, power loss, disk errors or unrelated firmware behavior. Backups and physical laptop testing remain necessary.
